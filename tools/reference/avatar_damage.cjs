// Vary only the horizontal separation of a resizing stack and a stationary RTL stack.
const fs=require('node:fs'), assert=require('node:assert/strict')
const {chromium}=require('playwright-core'),{capture,settle}=require('./stable.cjs')
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['avatar_groups.jsx'],bundle:true,write:false}).outputFiles[0].text
const root=fs.mkdtempSync('../../target/rust/avatar-damage-')
console.log(root)
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const shift of [-6,-4,-2,0,1,4]) for(const gap of [-2,-1,0,1,2]){
      const tag=shift+'_'+gap
      const page=await browser.newPage({offline:true,locale:'en-US',viewport:{width:360,height:520},deviceScaleFactor:1,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(()=>{window.dark=true;window.localDir=true;window.direction=false})
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-AvatarGroup')
      await page.addStyleTag({content:`[aria-label="Right to left"]{position:relative;left:${shift}px}
        [aria-label="Design"]{position:relative;left:${shift+gap}px}`})
      const states=[],cdp=await page.context().newCDPSession(page)
      for(const [i,key] of ['start','Tab','Enter'].entries()){
        if(i)await page.keyboard.press(key)
        await settle(page)
        const boxes=await page.evaluate(()=>[...document.querySelectorAll('.fui-AvatarGroup')].map(g=>{
          return [...g.querySelectorAll('.fui-Avatar')].map(a=>{
            const {x,y,width,height}=a.getBoundingClientRect()
            return [x,y,width,height]
          })
        }))
        const sample=await capture(page,root+'/'+tag+'-'+i+'.png',{caret:'initial'})
        states.push({boxes,sample})
        await cdp.send('Accessibility.getFullAXTree')
      }
      fs.writeFileSync(root+'/'+tag+'.json',JSON.stringify(states))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
