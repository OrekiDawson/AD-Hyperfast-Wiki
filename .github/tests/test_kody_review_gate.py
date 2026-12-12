#!/usr/bin/env python3
"""Static contract for the shared Kody Gate caller."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / "workflows" / "kody-review-gate.yml"
TEXT = WORKFLOW.read_text(encoding="utf-8")
WEB_SHA = "ed1246fa15bc05084dcb21dab2e3321f95364d3b"
SCRIPT_SHA256 = "f29ceb9761ecf88edb965f55b80fe8c8b88d39c330084a5a97f0ec136134413f"


class KodyReviewGateContractTests(unittest.TestCase):
    def test_uses_only_hosted_runner(self):
        self.assertIn("runs-on: ubuntu-latest", TEXT)
        self.assertNotRegex(TEXT, r"(?m)^\s*runs-on:\s*self-hosted\b")
        self.assertNotIn("avd", TEXT.lower())

    def test_never_executes_pull_request_code(self):
        self.assertNotIn("actions/checkout", TEXT)
        self.assertNotIn("${{ secrets.", TEXT)
        self.assertNotIn("github.event.pull_request.head.repo", TEXT)
        self.assertNotIn("github.event.pull_request.head.ref", TEXT)
        # The implementation checks out nothing and reads all state through APIs.
        self.assertNotRegex(TEXT, re.compile(r"(?m)^\s*-\s+name:.*checkout", re.IGNORECASE))

    def test_shared_checker_is_immutable_and_checksum_verified(self):
        self.assertIn(f"WEB_SHA: {WEB_SHA}", TEXT)
        self.assertIn(f"WEB_SCRIPT_SHA256: {SCRIPT_SHA256}", TEXT)
        self.assertIn("scripts/check_kody_review.sh?ref=$WEB_SHA", TEXT)
        self.assertIn('sha256sum --check --status', TEXT)
        self.assertIn('wc -c < "$checker"', TEXT)

    def test_official_receipt_and_head_are_required_by_shared_checker(self):
        self.assertIn("github.event.check_run.app.id == 413034", TEXT)
        self.assertIn("github.event.check_run.name == 'Kody Code Review'", TEXT)
        self.assertIn('bash "$checker" "$SHA" "$NUMBER"', TEXT)
        self.assertIn("result=failure", TEXT)
        self.assertIn("result=success", TEXT)

    def test_gate_name_and_permissions_are_exact(self):
        self.assertIn("checks: write", TEXT)
        self.assertIn("contents: read", TEXT)
        self.assertIn("issues: read", TEXT)
        self.assertIn("pull-requests: read", TEXT)
        self.assertNotIn("contents: write", TEXT)
        self.assertNotIn("id-token: write", TEXT)
        self.assertEqual(TEXT.count("name='Kody Review Gate'"), 1)
        self.assertEqual(TEXT.count("name: 核验 Kody 审查"), 1)

    def test_no_paid_trigger_or_environment_mutation(self):
        lowered = TEXT.lower()
        for forbidden in ("@kody start-review", "kody-trigger", "environment:",
                          "git push", "gh pr create", "gh pr merge", "gh release"):
            self.assertNotIn(forbidden, lowered)

    def test_duplicate_workflow_triggers_are_rejected(self):
        for field in ("pr_number", "check_run_id", "inputs."):
            self.assertNotIn(field, TEXT)

    def test_ci_executes_contract_tests(self):
        ci = (WORKFLOW.parent / "pr-check.yml").read_text(encoding="utf-8")
        self.assertIn("python3 -m unittest discover -s .github/tests", ci)
        self.assertIn("test_kody_review_gate.py", ci)

    def test_candidates_are_reconciled_by_exact_head(self):
        self.assertIn("group: kody-review-gate-${{ matrix.candidate.sha }}", TEXT)
        self.assertIn("fromJSON(needs.candidates.outputs.rows)", TEXT)
        self.assertIn("needs.candidates.result == 'success'", TEXT)
        self.assertEqual(TEXT.count('[[ "$current" =~ ^[0-9a-f]{40}$ ]] || {'), 2)
        self.assertEqual(TEXT.count('::error::无法读取有效 PR HEAD'), 2)
        self.assertRegex(
            TEXT,
            r'\[\[ "\$current" =~ \^\[0-9a-f\]\{40\}\$ \]\] \|\| \{\s*'
            r'echo "::error::无法读取有效 PR HEAD[^\n]*\n\s*exit 1',
        )
        self.assertEqual(TEXT.count('[[ "$current" == "$SHA" ]] || {'), 2)
        self.assertEqual(TEXT.count('Kody Review Gate: NOT RUN'), 2)
        self.assertRegex(
            TEXT,
            r'\[\[ "\$current" == "\$SHA" \]\] \|\| \{\s*'
            r'echo "::warning::PR HEAD 已变化[^\n]*\n'
            r'\s*echo "Kody Review Gate: NOT RUN[^\n]*\n\s*exit 0',
        )
        self.assertRegex(
            TEXT,
            r'\[\[ "\$current" == "\$SHA" \]\] \|\| \{\s*'
            r'echo "::warning::核验期间 PR HEAD 已变化[^\n]*\n'
            r'\s*echo "Kody Review Gate: NOT RUN[^\n]*\n\s*exit 0',
        )
        self.assertNotIn("::error::PR HEAD 已变化", TEXT)
        self.assertNotIn("::error::核验期间 PR HEAD 已变化", TEXT)

    def test_existing_checks_are_converged_and_failures_have_safe_summary(self):
        self.assertIn('| .[].id', TEXT)
        self.assertIn('while read -r check_id', TEXT)
        self.assertIn("未取得官方 Kody 完整回执，或仍有未解决线程。", TEXT)
        self.assertNotIn("max_by(.id)", TEXT.split("name='Kody Review Gate'", 1)[1])

    def test_previous_head_refresh_keeps_current_pr_on_api_failure(self):
        main = "a" * 40
        prior = "b" * 40
        current = {"number": 184, "state": "open", "head": {"sha": main},
                   "base": {"ref": "main", "repo": {"id": 1458464737}}}
        other = {**current, "number": 185, "head": {"sha": prior}, "body": "large" * 45000}
        selector = textwrap.dedent(TEXT.split("        run: |\n", 1)[1].split("\n  reconcile:", 1)[0])
        commands = r"""
gh() {
  if [[ "$*" == *"/pulls/184" ]]; then cat current.json; return; fi
  [[ "$*" == *"/commits/$PRIOR_SHA/pulls?per_page=100"* ]] || return 2
  touch prior-query-seen
  if [[ "$LOOKUP_OK" == 1 ]]; then cat previous.json; else return 1; fi
}
"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "current.json").write_text(json.dumps(current), encoding="utf-8")
            (root / "previous.json").write_text(json.dumps([[other]]), encoding="utf-8")
            (root / "select.sh").write_bytes((commands + selector).encode("utf-8"))
            for lookup_ok in ("0", "1"):
                with self.subTest(lookup_ok=lookup_ok):
                    subprocess.run(["bash", "select.sh"], cwd=root, check=True, timeout=55, env={
                        **os.environ, "GITHUB_EVENT_NAME": "pull_request_target", "GITHUB_OUTPUT": "output.txt",
                        "GITHUB_REPOSITORY": "OrekiDawson/AD-Oreki-Wiki", "GITHUB_REPOSITORY_ID": "1458464737",
                        "PR_NUMBER": "184", "HEAD_SHA": "", "PRIOR_SHA": prior, "LOOKUP_OK": lookup_ok,
                    }, capture_output=True)
                    (root / "prior-query-seen").unlink()
                    rows = json.loads((root / "output.txt").read_text(encoding="utf-8").splitlines()[-1][5:])
                    expected = [184, 185] if lookup_ok == "1" else [184]
                    self.assertEqual([row["number"] for row in rows], expected)

    def test_trusted_events_are_bounded(self):
        for event in ("pull_request_target", "check_run", "issue_comment",
                      "workflow_run", "push", "schedule", "workflow_dispatch"):
            self.assertIn(f"{event}:", TEXT)
        self.assertIn("github.ref == 'refs/heads/main'", TEXT)
        signal = (WORKFLOW.parent / "wiki-review-event.yml").read_text(encoding="utf-8")
        self.assertIn("permissions: {}", signal)
        for event in ("pull_request_review", "pull_request_review_comment"):
            self.assertNotIn(f"{event}:", TEXT)
            self.assertIn(f"{event}:", signal)
        self.assertNotIn("actions/checkout", signal)
        self.assertIn("author_association == 'OWNER'", TEXT)
        self.assertIn("github.event.comment.user.login == 'kody-ai[bot]'", TEXT)



class WikiQualityGateRoutingTests(unittest.TestCase):
    repo = {"id": 1458464737}
    bot = {"id": 49699333, "login": "dependabot[bot]", "type": "Bot"}
    head = "b" * 40
    main = "a" * 40
    merge = "c" * 40

    def reconcile(self, *, user=None, files=None, commits=None, head_manifest=None, job_success=True, share_head=False, official_review=False, lookup_failed=False, merged_bot=False, prior_exemption=False, missing_merge=False, retry_merge=False, strict=True, license_skip=True, fail_head_write=False, fail_merge_write=False, fail_license_lookup=False, head_moves=False, head_refresh_fails=False, transient_merge_write=False, transient_head_refresh=False, compensation_case=""):
        pr_number = 184
        base = {"ref": "main", "repo": self.repo, "sha": self.main}
        head_ref = {"repo": self.repo, "sha": self.head}
        files = files if files is not None else ["package-lock.json", "package.json"]
        commits = commits if commits is not None else [
            {"sha": self.head, "author": self.bot, "commit": {"verification": {"verified": True, "reason": "valid"}}},
        ]
        fixtures = {
            "pr": {"number": pr_number, "state": "closed" if merged_bot else "open", "draft": False,
                   "head": head_ref, "base": base, "user": self.bot if user is None else user,
                   "changed_files": len(files), "commits": len(commits), "merged_at": "now" if merged_bot else None},
            "base": {"scripts": {"test": "node --test"}, "dependencies": {"example": "1.0.0"}},
            "manifest": head_manifest or {"scripts": {"test": "node --test"}, "dependencies": {"example": "1.0.1"}},
            "files": [[{"filename": path, "status": "modified"} for path in files]],
            "associated": [[{"state": "open", "head": head_ref, "base": base, "number": number}
                            for number in ([184, 185] if share_head else [184])]],
            "commits": [commits],
            "official": [{"check_runs": [{
                "id": 321, "name": "Kody Code Review", "head_sha": self.head,
                "app": {"id": 413034, "slug": "kody-ai"}, "status": "completed",
                "conclusion": "success" if official_review else "skipped",
                "output": {"title": "Code Review Skipped",
                           "summary": "User Not Licensed — Assign seat to user" if license_skip else "BYOK Configuration Required"},
            }]}],
            "rules": [{"type": "required_status_checks", "parameters": {
                "strict_required_status_checks_policy": strict,
                "required_status_checks": [{"context": "Kody Review Gate", "integration_id": 15368}],
            }}],
            "runs": {"workflow_runs": [{"id": 912, "event": "pull_request", "head_sha": self.head,
                                       "head_repository": self.repo, "path": ".github/workflows/pr-check.yml",
                                       "pull_requests": [{"number": pr_number, "head": head_ref, "base": base}],
                                       "run_attempt": 1, "status": "completed", "conclusion": "success"}]},
            "jobs": [{"jobs": [
                {"name": "Wiki PR CI", "conclusion": "success", "steps": [{
                    "name": "Wiki dependency security and license", "conclusion": "success" if job_success else "skipped",
                }]},
                {"name": "Wiki browser acceptance", "conclusion": "success"},
            ]}],
        }
        # Synthetic stdout records attempted publication without calling GitHub.
        shell = r"""
gh() {
  case "$*" in
    *"/commits/"*"/pulls?"*)
      [[ "$LOOKUP_FAILED" == 0 ]] || return 1
      cat associated.json
      ;;
    *"/pulls/184/files?"*) cat files.json ;;
    *"/pulls/184/commits?"*) cat commits.json ;;
    *"/pulls/184 --jq .head.sha")
      if [[ "$HEAD_REFRESH_FAILS" == 1 && -e head-read ]]; then return 1; fi
      if [[ "$TRANSIENT_HEAD_REFRESH" == 1 && -e head-read && ! -e head-read-retried ]]; then
        touch head-read-retried
        return 1
      fi
      touch head-read
      if [[ -e head-moved ]]; then printf '%040d\n' 0; else printf '%s\n' "$SHA"; fi
      ;;
    *"/pulls/184") cat pr.json ;;
    *"/rules/branches/main") cat rules.json ;;
    *"/branches/main"*) printf '%s\n' "$TEST_MAIN" ;;
    *"/git/ref/pull/184/merge"*)
      if [[ "$HEAD_MOVES" == 1 ]]; then touch head-moved; fi
      if [[ -e merge-moved ]]; then printf '%s\n' "$REPLACEMENT_MERGE"; return; fi
      if [[ "$MISSING_MERGE" == 1 ]]; then echo "gh: Not Found (HTTP 404)" >&2; return 1; fi
      if [[ "$RETRY_MERGE" == 1 && ! -e retried ]]; then
        touch retried
        echo "gh: Service unavailable (HTTP 503)" >&2
        return 1
      fi
      printf '%s\n' "$TEST_MERGE"
      ;;
    *"/git/commits/$TEST_MERGE") jq -nc --arg base "$TEST_MAIN" --arg head "$SHA" '{parents:[{sha:$base},{sha:$head}]}' ;;
    *"/git/commits/$REPLACEMENT_MERGE") jq -nc --arg base "$TEST_MAIN" --arg head "$SHA" '{parents:[{sha:$base},{sha:$head}]}' ;;
    *"/compare/"*) printf '%s\n' "$TEST_MAIN" ;;
    *"package.json?ref=$TEST_MAIN") cat base.json ;;
    *"package.json?ref=$SHA") cat manifest.json ;;
    *"/pr-check.yml/runs"*) cat runs.json ;;
    *"/attempts/1/jobs?"*) cat jobs.json ;;
    *"check_name=Kody%20Code%20Review"*)
      [[ "$FAIL_LICENSE_LOOKUP" == 0 ]] || return 1
      cat official.json
      ;;
    *"/contents/scripts/check_kody_review.sh"*) cat fake-checker.sh ;;
    *"-X POST"*|*"-X PATCH"*)
      if [[ -n "$COMPENSATION_CASE" && "$*" == *"head_sha=$TEST_MERGE"* ]]; then
        if [[ "$COMPENSATION_CASE" == moved ]]; then touch head-moved; fi
        if [[ "$COMPENSATION_CASE" == merge_moved || "$COMPENSATION_CASE" == merge_written ]]; then touch merge-moved; fi
        if [[ "$COMPENSATION_CASE" == merge_written ]]; then
          for argument in "$@"; do
            if [[ "$argument" == external_id=* ]]; then printf '%s\n' "${argument#external_id=}" > merge-issued; fi
          done
        fi
        return 1
      fi
      if [[ "$COMPENSATION_CASE" == double_failure && "$*" == *"/check-runs/76"* ]]; then return 1; fi
      if [[ "$FAIL_HEAD_WRITE" == 1 && "$*" == *"head_sha=$SHA"* ]]; then return 1; fi
      if [[ "$FAIL_MERGE_WRITE" == 1 && "$*" == *"/check-runs/75"* ]]; then return 1; fi
      if [[ "$TRANSIENT_MERGE_WRITE" == 1 && "$*" == *"/check-runs/75"* && ! -e merge-write-retried ]]; then
        touch merge-write-retried
        return 1
      fi
      printf '%s\n' "$@" >> published.txt
      if [[ "$*" == *"/check-runs/75"* ]]; then
        for argument in "$@"; do
          if [[ "$argument" == conclusion=* ]]; then printf '%s %s\n' "$TEST_MERGE" "${argument#conclusion=}"; fi
        done
      fi
      receipt_sha=
      if [[ "$*" == *"/check-runs/76"* ]]; then receipt_sha="$SHA"; fi
      if [[ "$*" == *"/check-runs/77"* ]]; then receipt_sha="$REPLACEMENT_MERGE"; fi
      if [[ -n "$receipt_sha" ]]; then
        for argument in "$@"; do
          if [[ "$argument" == conclusion=* ]]; then
            printf '%s %s\n' "$receipt_sha" "${argument#conclusion=}"
          fi
        done
      fi
      ;;
    *"/commits/$TEST_MERGE/check-runs?"*"length") printf '%s\n' "$PRIOR_EXEMPTION" ;;
    *"/commits/$TEST_MERGE/check-runs?"*)
      if [[ -e merge-issued ]]; then
        jq -nc --arg owner "$(cat merge-issued)" '{check_runs:[
          {id:75,app:{slug:"github-actions"},name:"Kody Review Gate",conclusion:"neutral",external_id:$owner},
          {id:78,app:{slug:"github-actions"},name:"Kody Review Gate",conclusion:"neutral",external_id:"其他签发批次"},
          {id:79,app:{slug:"github-actions"},name:"Kody Review Gate",conclusion:"success",external_id:$owner}
        ]}' | jq -r "${@: -1}"
      elif [[ "$PRIOR_EXEMPTION" == 1 ]]; then
        printf '75\n'
      fi ;;
    *"/commits/$REPLACEMENT_MERGE/check-runs?"*) printf '77\n' ;;
    *"/commits/$SHA/check-runs?"*)
      if [[ -e published.txt && -n "$COMPENSATION_CASE" ]]; then printf '76\n'; fi ;;
    *"/check-runs?"*) ;;
    *) printf 'Unexpected API call: %s\n' "$*" >&2; return 1 ;;
  esac
}
"""
        checker = b'echo "official review passed"; exit 0\n' if official_review else b'echo "official review missing"; exit 1\n'
        checker += b"#" + b"x" * (4905 - len(checker))
        self.assertEqual(len(checker), 4906)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, payload in fixtures.items():
                (root / f"{name}.json").write_text(json.dumps(payload), encoding="utf-8")
            (root / "fake-checker.sh").write_bytes(checker)
            step = textwrap.dedent(TEXT.split("      - name: 更新独立审查检查", 1)[1].split("        run: |\n", 1)[1])
            (root / "runner.sh").write_bytes((shell + step).encode("utf-8"))
            process = subprocess.run(["bash", "runner.sh"], cwd=root, check=False, capture_output=True,
                                     encoding="utf-8", timeout=55, env={
                **os.environ, "RUNNER_TEMP": ".", "GITHUB_STEP_SUMMARY": "summary.txt",
                "GITHUB_REPOSITORY": "OrekiDawson/AD-Oreki-Wiki", "GITHUB_REPOSITORY_ID": "1458464737",
                "NUMBER": str(pr_number), "SHA": self.head, "TEST_MAIN": self.main, "TEST_MERGE": self.merge,
                "REPLACEMENT_MERGE": "d" * 40,
                "WEB_SOURCE": "fixture/wiki", "WEB_SHA": self.main,
                "WEB_SCRIPT_SHA256": hashlib.sha256(checker).hexdigest(),
                "LOOKUP_FAILED": "1" if lookup_failed else "0",
                "PRIOR_EXEMPTION": "1" if prior_exemption else "0",
                "MISSING_MERGE": "1" if missing_merge else "0",
                "RETRY_MERGE": "1" if retry_merge else "0",
                "FAIL_HEAD_WRITE": "1" if fail_head_write else "0",
                "FAIL_MERGE_WRITE": "1" if fail_merge_write else "0",
                "FAIL_LICENSE_LOOKUP": "1" if fail_license_lookup else "0",
                "HEAD_MOVES": "1" if head_moves else "0",
                "HEAD_REFRESH_FAILS": "1" if head_refresh_fails else "0",
                "TRANSIENT_MERGE_WRITE": "1" if transient_merge_write else "0",
                "TRANSIENT_HEAD_REFRESH": "1" if transient_head_refresh else "0",
                "COMPENSATION_CASE": compensation_case,
            })
            if lookup_failed:
                self.assertEqual(process.returncode, 1)
                self.assertFalse((root / "published.txt").exists())
                return process.stdout
            self.assertEqual(process.returncode, 1 if fail_head_write or fail_merge_write or compensation_case else 0,
                             process.stderr)
            if merged_bot or head_moves:
                self.assertFalse((root / "published.txt").exists())
                return
            published = root / "published.txt"
            if compensation_case:
                return process.stdout, published.read_text(encoding="utf-8")
            return published.read_text(encoding="utf-8") if published.exists() else ""

    def test_merged_dependency_does_not_replace_original_receipt(self):
        self.reconcile(merged_bot=True)

    def test_trusted_pass_keeps_kody_inapplicable(self):
        published = self.reconcile()
        self.assertIn("name=Kody Review Gate", published)
        self.assertIn("conclusion=neutral", published)
        self.assertIn("Kody 不适用", published)
        self.assertIn(f"head_sha={self.merge}", published)
        self.assertIn(f"head_sha={self.head}", published)

    def test_neutral_never_reaches_merge_if_head_write_fails(self):
        self.assertEqual(self.reconcile(fail_head_write=True), "")

    def test_moving_head_during_merge_lookup_has_no_writes(self):
        self.reconcile(head_moves=True)

    def test_unconfirmed_compensation_reports_head_for_next_reconciliation(self):
        log, published = self.reconcile(compensation_case="double_failure")
        self.assertIn(f"无法确认 HEAD {self.head} 已撤销", log)
        self.assertIn("conclusion=neutral", published)
        self.assertNotIn("conclusion=failure", published)

    def test_replaced_head_during_publication_is_not_compensated(self):
        log, published = self.reconcile(compensation_case="moved")
        self.assertIn("跳过旧回执补偿", log)
        self.assertNotIn("/check-runs/76", published)
        self.assertNotIn("conclusion=failure", published)

    def test_regenerated_test_merge_is_reconciled_instead_of_the_old_reference(self):
        _, published = self.reconcile(compensation_case="merge_moved")
        for receipt in ("/check-runs/77", "/check-runs/76"):
            with self.subTest(receipt=receipt):
                self.assertRegex(published, rf"{receipt}\n-f\nstatus=completed\n-f\nconclusion=failure\n")
        self.assertNotIn("/check-runs/75", published)

    def test_compensation_revokes_uncertain_write_on_replaced_merge_only_when_owned(self):
        _, published = self.reconcile(compensation_case="merge_written")
        for receipt in ("/check-runs/77", "/check-runs/75", "/check-runs/76"):
            with self.subTest(receipt=receipt):
                self.assertRegex(published, rf"{receipt}\n-f\nstatus=completed\n-f\nconclusion=failure\n")
        self.assertNotIn("/check-runs/78", published)
        self.assertNotIn("/check-runs/79", published)

    def test_non_strict_branch_cannot_receive_dependency_exemption(self):
        published = self.reconcile(strict=False)
        self.assertNotIn("conclusion=neutral", published)
        self.assertIn("最新主干约束或统一必需检查来源未生效", published)

    def test_other_official_skip_reasons_cannot_receive_dependency_exemption(self):
        published = self.reconcile(license_skip=False)
        self.assertNotIn("conclusion=neutral", published)
        self.assertIn("conclusion=failure", published)

    def test_official_dependency_review_survives_missing_merge_ref_and_failing_ci(self):
        published = self.reconcile(official_review=True, job_success=False, missing_merge=True)
        self.assertIn("conclusion=success", published)
        self.assertIn(f"head_sha={self.head}", published)
        self.assertNotIn(f"head_sha={self.merge}", published)
        self.assertNotIn("conclusion=neutral", published)

    def test_normal_official_success_updates_existing_merge_gate_after_head(self):
        published = self.reconcile(official_review=True, prior_exemption=True)
        self.assertLess(published.index(f"head_sha={self.head}"), published.index("/check-runs/75"))
        self.assertEqual(published.count("conclusion=success"), 2)

    def test_normal_official_success_is_published_before_optional_head_refresh(self):
        published = self.reconcile(official_review=True, prior_exemption=True, head_refresh_fails=True)
        self.assertIn(f"head_sha={self.head}", published)
        self.assertIn("conclusion=success", published)
        self.assertNotIn("/check-runs/75", published)

    def test_license_query_failure_falls_back_to_independent_review(self):
        published = self.reconcile(official_review=True, fail_license_lookup=True)
        self.assertIn("conclusion=success", published)
        self.assertNotIn("conclusion=neutral", published)

    def test_skipped_dependency_validation_cannot_satisfy_gate(self):
        published = self.reconcile(job_success=False)
        self.assertIn("conclusion=failure", published)
        self.assertIn("等待以最新 main 为基线的合格依赖验证", published)
        self.assertIn(f"head_sha={self.merge}", published)
        self.assertIn(f"head_sha={self.head}", published)

    def test_transient_merge_lookup_retries_before_writing_neutral(self):
        published = self.reconcile(retry_merge=True)
        self.assertIn("conclusion=neutral", published)
        self.assertIn(f"head_sha={self.merge}", published)

    def test_missing_merge_ref_writes_failure_on_head(self):
        published = self.reconcile(missing_merge=True)
        self.assertIn(f"head_sha={self.head}", published)
        self.assertIn("conclusion=failure", published)
        self.assertIn("尚未提供测试合并提交", published)

    def test_failed_rerun_replaces_test_merge_exemption(self):
        published = self.reconcile(job_success=False, prior_exemption=True)
        self.assertIn("/check-runs/75", published)
        self.assertIn("conclusion=failure", published)
        self.assertIn(f"head_sha={self.head}", published)
        self.assertLess(published.index("/check-runs/75"), published.index(f"head_sha={self.head}"))

    def test_interrupted_head_write_leaves_test_merge_exemption_revoked(self):
        published = self.reconcile(job_success=False, prior_exemption=True, fail_head_write=True)
        self.assertIn("/check-runs/75", published)
        self.assertIn("conclusion=failure", published)
        self.assertNotIn(f"head_sha={self.head}", published)

    def test_merge_write_failure_still_revokes_head_and_reports_failure(self):
        published = self.reconcile(job_success=False, prior_exemption=True, fail_merge_write=True)
        self.assertIn(f"head_sha={self.head}", published)
        self.assertIn("conclusion=failure", published)

    def test_revoke_retries_transient_head_refresh_and_merge_update(self):
        published = self.reconcile(job_success=False, prior_exemption=True,
                                   transient_head_refresh=True, transient_merge_write=True)
        self.assertLess(published.index("/check-runs/75"), published.index(f"head_sha={self.head}"))
        self.assertEqual(published.count("conclusion=failure"), 2)

    def test_official_review_updates_existing_merge_gate_after_head_write_failure(self):
        published = self.reconcile(official_review=True, prior_exemption=True, fail_head_write=True)
        self.assertNotIn(f"head_sha={self.head}", published)
        self.assertIn("/check-runs/75", published)
        self.assertIn("conclusion=success", published)

    def test_shared_commit_cannot_receive_dependency_exemption(self):
        published = self.reconcile(share_head=True)
        self.assertIn("conclusion=failure", published)
        self.assertIn("缺少唯一可核验的主干 PR 归属", published)

    def test_lookup_failure_reports_retry_without_overwriting_status(self):
        self.assertIn("无法读取当前 HEAD 的 PR 归属，请重试核验", self.reconcile(lookup_failed=True))

    def test_shared_commit_also_cannot_reuse_an_official_result(self):
        human = {"id": 17, "login": "contributor", "type": "User"}
        valid = self.reconcile(user=human, official_review=True)
        blocked = self.reconcile(user=human, official_review=True, share_head=True)
        self.assertIn("conclusion=success", valid)
        self.assertIn("conclusion=failure", blocked)
        self.assertIn("缺少唯一可核验的主干 PR 归属", blocked)

    def test_identity_scope_and_manifest_are_all_required(self):
        for fixture in (
            {"user": {**self.bot, "id": 17}},
            {"files": ["package-lock.json", ".github/workflows/pr-check.yml"]},
            {"commits": [{"sha": self.head, "author": self.bot, "commit": {"verification": {"verified": False}}}]},
            {"head_manifest": {"scripts": {"test": "another-command"}, "dependencies": {"example": "1.0.1"}}},
        ):
            with self.subTest(fixture=fixture):
                published = self.reconcile(**fixture)
                self.assertIn("conclusion=failure", published)
                self.assertIn("official review missing", published)

if __name__ == "__main__":
    unittest.main()
