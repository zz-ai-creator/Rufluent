const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['progress.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function captureMotion(page,file,recordInstability=false){
  await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
  const hashes=[]
  for(let i=0;i<5;i++){
    await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
    const data=await page.screenshot({path:file+'.'+i+'.png'})
    hashes.push(require('node:crypto').createHash('sha256').update(data).digest('hex'))
  }
  if(new Set(hashes).size!==1){
    if(!recordInstability)assert.fail('Unstable frames: '+file)
    return hashes
  }
  fs.copyFileSync(file+'.0.png',file)
  return hashes
}
async function run(){
  const output='../../target/progress'
  fs.mkdirSync(output,{recursive:true})
  const root=fs.mkdtempSync(output+'/reference-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={capture:root.split('/').at(-1),version,browser:browser.version(),cases:{},motion:{},limits:{},pending:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:240,height:200},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-ProgressBar')
      const key=scheme+'-'+scale
      report.cases[key]=[]
      for(let step=0;step<5;step++){
        if(step){
          await page.locator('button').click()
          await page.mouse.move(1,1)
          await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        }
        const hashes=await capture(page,root+'/'+key+'-'+step+'.png')
        const rows=await page.locator('[role=progressbar]').evaluateAll(nodes=>nodes.map(el=>{
          function box(n){
            const {x,y,width,height}=n.getBoundingClientRect()
            const {backgroundColor,borderRadius}=getComputedStyle(n)
            return {x,y,width,height,backgroundColor,borderRadius}
          }
          return {name:el.ariaLabel,min:Number(el.getAttribute("aria-valuemin")),max:Number(el.getAttribute("aria-valuemax")),rail:box(el),bar:box(el.querySelector('.fui-ProgressBar__bar')),value:el.getAttribute('aria-valuenow')}
        }))
        assert.equal(rows.length,6)
        report.cases[key].push({hashes,rows})
      }
      // Seek the actual browser transition, without estimating easing in the test.
      await page.reload()
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-ProgressBar__bar')
      await page.evaluate(async()=>{
        await document.fonts.ready
        const bar=document.querySelector('.fui-ProgressBar__bar')
        bar.getBoundingClientRect()
        document.querySelector('button').click()
        await new Promise(done=>requestAnimationFrame(done))
        const anim=bar.getAnimations().find(a=>a.transitionProperty==='width')
        if(!anim || anim.effect.getTiming().duration!==300)throw Error('Missing width transition')
        anim.pause()
        await anim.ready
        window.motion=anim
      })
      const samples=[]
      for(const time of [0,75,150,225,300]){
        const width=await page.evaluate(ms=>{
          window.motion.currentTime=ms
          return document.querySelector('.fui-ProgressBar__bar').getBoundingClientRect().width
        },time)
        const hashes=await captureMotion(page,root+'/'+key+'-motion-'+time+'.png')
        samples.push({time,width,hashes})
      }
      report.motion[key]=samples
      await page.reload()
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>{window.scheme=v;window.limits=true},scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-ProgressBar')
      report.limits[key]=await page.locator('[role=progressbar]').evaluateAll(nodes=>nodes.map(el=>{
        const attr=name=>el.hasAttribute(name)?Number(el.getAttribute(name)):null
        const bar=el.querySelector('.fui-ProgressBar__bar')
        return {name:el.ariaLabel,min:attr('aria-valuemin'),max:attr('aria-valuemax'),now:attr('aria-valuenow'),
          width:bar.getBoundingClientRect().width,fill:getComputedStyle(bar).backgroundColor}
      }))
      assert.equal(report.limits[key].length,6)
      await page.close()
      for(const reducedMotion of ['no-preference','reduce']){
        const probe=await browser.newPage({viewport:{width:240,height:200},deviceScaleFactor:scale,reducedMotion})
        await probe.setContent('<body style="margin:0"><main></main></body>')
        await probe.evaluate(v=>{window.scheme=v;window.limits=true},scheme)
        await probe.addScriptTag({content:code})
        await probe.waitForFunction(()=>document.getAnimations().some(a=>a.effect.getTiming().iterations===Infinity))
        await probe.evaluate(async()=>{
          await document.fonts.ready
          const motions=document.getAnimations().filter(a=>a.effect.getTiming().iterations===Infinity)
          if(motions.length!==1 || motions[0].effect.getTiming().duration!==3000)throw Error('Unexpected indeterminate animation')
          window.motion=motions[0]
          window.motion.pause()
          await window.motion.ready
        })
        const series=[]
        for(const time of [0,750,1500,2250,3000]){
          const frame=await probe.evaluate(ms=>{
            window.motion.currentTime=ms
            const el=document.querySelector('.fui-ProgressBar__bar')
            const {x,width}=el.getBoundingClientRect()
            const {opacity,backgroundImage}=getComputedStyle(el)
            return {x,width,opacity:Number(opacity),backgroundImage}
          },time)
          const hashes=await captureMotion(probe,root+'/'+key+'-'+reducedMotion+'-'+time+'.png',true)
          series.push({time,...frame,hashes})
        }
        report.pending[key+'-'+reducedMotion]=series
        await probe.close()
      }
    }
    const unstable=Object.entries(report.pending).flatMap(([key,frames])=>frames.filter(f=>new Set(f.hashes).size!==1).map(f=>[key,f.time]))
    report.unstable=unstable
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
    fs.copyFileSync(root+'/reference.json',output+'/reference.json')
    assert.deepEqual(unstable,[])
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
