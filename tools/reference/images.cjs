const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const fluent=process.argv.includes('--fluent')
assert.deepEqual(process.argv.slice(2),fluent?['--fluent']:[])
const helper=fluent?require('./helper_button.cjs'):null
const code=require('esbuild').buildSync({entryPoints:['images.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync(fluent?'../../target/rust/images-fluent-web-':'../../target/rust/images-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:448,height:200},deviceScaleFactor:scale,...(fluent?{colorScheme:theme,offline:true}:{}),reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      const bands=fs.readFileSync('../../examples/images/src/bands.svg').toString('base64')
      await page.evaluate(data=>window.bands='data:image/svg+xml;base64,'+data,bands)
      await page.evaluate(()=>{
        window.native=[]
        for(const type of ['load','error']){
          document.addEventListener(type,e=>{
            if(e.target.id==='preview') window.native.push([e.type,e.target.id,e.bubbles,e.cancelable])
          },true)
        }
      })
      if(fluent)await helper.observe(page)
      await page.addScriptTag({content:code})
      const events=[],keys=[]
      for(const state of ['L','LE','LEL']){
        if(fluent){
          const button=page.getByRole('button',{name:'Switch',exact:true})
          if(state==='LE'){
            await page.keyboard.press('Tab')
            keys.push('Tab')
            assert(await button.evaluate(el=>el===document.activeElement))
          }
          if(state!=='L'){
            const key=state==='LE'?'Enter':'Space'
            await page.keyboard.press(key)
            keys.push(key)
          }
        }else if(state!=='L') await page.getByRole('button',{name:'Switch'}).click()
        await page.waitForFunction(s=>document.querySelector('#log')?.textContent==='Events '+s,state)
        events.push(await page.locator('#log').textContent())
        const rows=await page.locator('img').evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          return {label:el.alt,x,y,width,height,loaded:el.complete&&el.naturalWidth>0}
        }))
        assert.equal(rows.length,13)
        assert(rows.every((r,i)=>r.loaded===(i!==12||state!=='LE')))
        const native=await page.evaluate(()=>window.native)
        assert.deepEqual(native,[...state].map(c=>[c==='L'?'load':'error','preview',false,false]))
        const path=root+'/'+key+'-'+state
        const frames=await capture(page,path+'.png',{store:root+'/frames'})
        const meta={version,browser:browser.version(),frames,rows,events,native}
        if(fluent){
          Object.assign(meta,{keys},await helper.controls(page))
          helper.checkImage(meta,state)
        }
        fs.writeFileSync(path+'.json',JSON.stringify(meta,null,2))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
