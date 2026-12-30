const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['strokes.jsx'],bundle:true,write:false}).outputFiles[0].text
function inspect(){
  const elements=[...document.querySelectorAll('.fui-ColorArea,.fui-ColorArea__thumb,.fui-AlphaSlider__rail,'+
    '.fui-AlphaSlider__thumb,.fui-ColorSlider__rail,.fui-ColorSlider__thumb,.fui-Image,.fui-Tag,.fui-InteractionTagPrimary,.fui-InteractionTagSecondary')]
  return elements.map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    const s=getComputedStyle(el)
    const slot=[...el.classList].find(t=>t.startsWith('fui-AlphaSlider'))||el.classList[0]
    return {name:el.getAttribute('aria-label')||el.alt||el.textContent||slot.slice(4),
      box:[x,y,width,height],edges:['Top','Right','Bottom','Left'].map(side=>s['border'+side+'Color'])}
  })
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/strokes-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:688,height:480},colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      const tile=fs.readFileSync('../../examples/themes/src/tile.svg').toString('base64')
      await page.evaluate(data=>window.tile='data:image/svg+xml;base64,'+data,tile)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-InteractionTagSecondary')
      await page.waitForSelector('.fui-AlphaSlider__rail')
      await page.waitForSelector('.fui-AlphaSlider__thumb')
      for(const mode of ['custom','standard','restore']){
        if(mode!=='custom') await page.mouse.click(64,32)
        await page.mouse.move(1,1)
        await settle(page)
        const rows=await page.evaluate(inspect)
        assert.equal(rows.length,19)
        assert.equal(new Set(rows.map(row=>row.name)).size,19)
        const hashes=await capture(page,root+'/'+key+'-'+mode+'.png',{frozen:true})
        assert.deepEqual(rows,await page.evaluate(inspect))
        states.push({rows,hashes,mode})
      }
      assert.deepEqual(states[0].rows,states[2].rows)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
