const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['images.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text

async function run(){
  const root='../../target/image-reference'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{},sizing:{}}
  try {
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:448,height:160},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(s=>window.scheme=s,scheme)
      for(const action of ['initial','Change','Fail','Reset']){
        if(action==='initial') {
          const assets={}
          for(const name of ['bands','other','broken','library']){
            const path=name==='library'?'kit/assets/bands':'assets/'+name
            assets[name]='data:image/png;base64,'+fs.readFileSync('../../examples/images/'+path+'.png').toString('base64')
          }
          await page.evaluate(data=>window.assets=data,assets)
          await page.addScriptTag({content:code})
        } else await page.getByRole('button',{name:action}).click()
        const broken=action==='Fail'
        await page.waitForFunction(failed=>{
          const avatar=document.querySelector('.fui-Avatar__image')
          return avatar?.complete && avatar.hidden===failed &&
            document.querySelector('#status').textContent===(failed?'Failed':'Loaded')
        },broken)
        const id=key+'-'+action
        const hashes=await capture(page,root+'/'+id+'.png')
        const boxes=await page.evaluate(()=>Array.from(document.querySelectorAll('.fui-Image,.fui-Avatar'),el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          return {x,y,width,height}
        }))
        assert.equal(boxes.length,7)
        report.cases[id]={hashes,boxes,broken}
      }
      await page.close()
      const sizes=await browser.newPage({viewport:{width:320,height:160},deviceScaleFactor:scale})
      await sizes.setContent('<body style="margin:0"><main></main></body>')
      await sizes.evaluate(({scheme,bands})=>Object.assign(window,{scheme,sizing:true,assets:{bands}}),
        {scheme,bands:'data:image/png;base64,'+fs.readFileSync('../../examples/images/assets/bands.png').toString('base64')})
      await sizes.addScriptTag({content:code})
      await sizes.waitForFunction(()=>document.images.length===8 && [...document.images].every(im=>im.naturalWidth))
      const boxes=await sizes.locator('img').evaluateAll(items=>items.map(el=>{
        const {x,y,width,height}=el.getBoundingClientRect()
        return {alt:el.alt,x,y,width,height}
      }))
      assert.deepEqual(boxes.map(b=>b.width),[64,80,80,32,64,80,80,32])
      report.sizing[key]={boxes,hashes:await capture(sizes,root+'/'+key+'-sizing.png')}
      await sizes.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report,null,2)+'\n')
  } finally { await browser.close() }
}
run().catch(error=>{console.error(error);process.exitCode=1})
