const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE);
function ratio(x,y){
  const rgb = s => s.match(/[0-9]+(?:\.[0-9]+)?/g).slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;});
  const l = s => rgb(s).reduce((p,v,i)=>p+v*[.2126,.7152,.0722][i],0);
  return (Math.max(l(x),l(y))+.05)/(Math.min(l(x),l(y))+.05);
}
(async()=>{
  const b=await chromium.launch({headless:true, args:['--renderer-process-limit=1']});
  try {
    for (const [width,scheme,theme,expected] of [[360,'dark','os','dark'],[360,'light','os','light'],[360,'dark','day','light'],[390,'light','night','dark'],[412,'light','black','dark'],[1280,'dark','night','dark']]){
      const page=await b.newPage({viewport:{width,height:840},colorScheme:scheme});
      await page.goto(pathToFileURL(path.join(__dirname,'fixture.html')).href);
      await page.evaluate(theme=>document.documentElement.className='skin-theme-clientpref-'+theme,theme);
      const x=await page.evaluate(()=>{
        const g=s=>getComputedStyle(document.querySelector(s));
        const t=document.querySelector('.oreki-table-scroll');
        const img=document.querySelector('figure img');
        return { bg:g('.oreki-panel').backgroundColor, fg:g('.oreki-panel').color, link:g('.oreki-panel a').color, red:g('.oreki-panel a.new').color,
          math:g('.oreki-math-display').color, mathbg:g('.oreki-math-display').backgroundColor,
          doc:document.documentElement.scrollWidth, viewport:innerWidth, wrapper:t.clientWidth, table:t.scrollWidth,
          imageBG:g('figure img').backgroundColor, imageFit: img.clientWidth <= document.querySelector('figure').clientWidth,
          outside:g('#outside').backgroundColor };
      });
      assert.equal(x.bg,expected==='dark'?'rgb(39, 41, 45)':'rgb(248, 249, 250)');
      const contrasts=[x.fg,x.link,x.red].map(c=>ratio(c,x.bg)); contrasts.push(ratio(x.math,x.mathbg));
      assert.ok(contrasts.every(n=>n>=4.5),JSON.stringify(contrasts));
      assert.equal(x.doc,x.viewport,'avoid full-page horizontal overflow');
      if(width<500) assert.ok(x.table>x.wrapper,'wide table scrolls locally');
      assert.equal(x.imageBG,'rgb(248, 249, 250)');
      assert.ok(x.imageFit);
      assert.equal(x.outside,'rgba(0, 0, 0, 0)');
      await page.locator('.oreki-table-scroll').focus();
      assert.equal(await page.locator('.oreki-table-scroll').evaluate(el=>getComputedStyle(el).outlineStyle),'solid');
      console.log(width,scheme,theme,expected,contrasts.map(x=>x.toFixed(2)).join('/'));
      if(width===360&&scheme==='dark'&&theme==='os')await page.screenshot({path:path.join(__dirname,'mobile-dark.png'),fullPage:true});
      if(width===1280)await page.screenshot({path:path.join(__dirname,'desktop-dark.png'),fullPage:true});
      await page.close();
    }
    console.log('PASS 6 theme/size combinations');
  } finally {await b.close();}
})().catch(e=>{ console.error(e);process.exitCode=1;});
