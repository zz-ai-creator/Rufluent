const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['spins.jsx'],bundle:true,write:false}).outputFiles[0].text

const pressed=process.argv[2]==='--pressed'
const keyboard=process.argv[2]==='--keyboard'
assert.equal(process.argv.length,pressed||keyboard?3:2)
const keys=['ArrowUp','ArrowDown','PageUp','PageDown','Home','End','ArrowUp','ArrowDown']
async function run(){
  const root=fs.mkdtempSync(keyboard?'../../target/rust/spin-keys-web-':pressed?'../../target/rust/spin-press-web-':'../../target/rust/spin-feedback-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,args:pressed||keyboard?['--num-raster-threads=1','--run-all-compositor-stages-before-draw']:[]})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:272,height:512},deviceScaleFactor:scale,offline:true,reducedMotion:'reduce'})
      if(pressed){
        await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
        await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
      }
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      await page.evaluate(()=>document.fonts.ready)
      const states=[]
      if(keyboard)await page.keyboard.press('Tab')
      const sequence=keyboard?keys.map((key,i)=>[i===7?2:0,key]):pressed?[[0,1],[0,2],[3,1],[4,1],[6,2],[7,1],[8,2],[9,1]]:[[0,0],[0,1],[0,2],[1,0],[2,0],[3,0],[3,1],[4,1],[4,2],[6,1],[7,1],[8,2],[9,1],[0,3]]
      for(const [index,part] of sequence){
        const el=page.locator('input').nth(index).locator('..')
        const box=await el.boundingBox()
        const target=keyboard?null:part===0?await el.locator('input').boundingBox():part===3?null:await el.locator('button').nth(part-1).boundingBox()
        const point=target?[Math.floor(target.x+target.width/2),Math.floor(target.y+target.height/2)]:[3,3]
        if(keyboard){
          if(index===2)await page.keyboard.press('Tab')
        }else await page.mouse.move(...point)
        for(const phase of keyboard?['keyDown','keyUp']:pressed?['pointerDown','pointerUp','pointerMove']:['pointerMove']){
          if(pressed){
            if(phase==='pointerDown')await page.mouse.down()
            else if(phase==='pointerUp')await page.mouse.up()
            else await page.mouse.move(3,3)
          }
          if(keyboard)await page.keyboard[phase==='keyDown'?'down':'up'](part)
          const file=root+'/'+key+'-'+states.length+'.png'
          const hashes=[]
          if(pressed){
            // Keep virtual time below the 300 ms repeat threshold while
            // allowing the compositor to settle on its own clock.
            await page.clock.runFor(64)
            await page.evaluate(()=>Promise.allSettled(document.getAnimations().map(a=>a.finished)))
            await page.clock.runFor(32)
            await new Promise(done=>setTimeout(done,300))
            await page.screenshot({caret:'initial'})
            for(let i=0;i<5;i++){
              const png=await page.screenshot({caret:'initial'})
              hashes.push(require('node:crypto').createHash('sha256').update(png).digest('hex'))
              if(!i)fs.writeFileSync(file,png)
              else if(hashes[i]!==hashes[0])fs.writeFileSync(file+'.'+i+'.png',png)
            }
            assert.equal(new Set(hashes).size,1)
          }else hashes.push(...await capture(page,file,{store:root+'/frames'}))
          const styles=await el.evaluate(root=>[root,...root.querySelectorAll('button')].map(el=>{
            const s=getComputedStyle(el)
            return [s.color,s.backgroundColor,s.borderTopColor,s.borderBottomColor]
          }))
          const editor=await el.locator('input').evaluate(n=>({value:n.value,focused:n===document.activeElement,label:n.getAttribute('aria-label')}))
          states.push({index,part,point,box,styles,hashes,phase,editor})
        }
      }
      const requests=await page.evaluate(()=>window.requests)
      assert.equal(requests.length,keyboard?6:pressed?7:0,JSON.stringify(requests))
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
