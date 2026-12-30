const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['messages.jsx'],bundle:true,write:false}).outputFiles[0].text
const rtl=process.argv.includes('--rtl')
const update=process.argv.includes('--update')
const resize=process.argv.includes('--resize')
assert(process.argv.length===2 || (process.argv.length===3 && (rtl||resize||update)))
async function run(){
  const out=fs.mkdtempSync('../../target/rust/messages-'+(rtl?'rtl-':update?'update-':resize?'resize-':'web-'))
  console.log(out)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:640,height:360},deviceScaleFactor:scale,reducedMotion:'reduce'})
      const errors=[]
      page.on('pageerror',e=>errors.push(e.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(flags=>Object.assign(window,flags),{dark:theme==='dark',update,rtl})
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-MessageBar')
      for(const action of update?[null,'Tab','Enter','Space']:resize?[640,260,245,310,640]:[null,'Tab','Enter','Tab','Tab','Space','Shift+Tab','Enter']){
        if(resize)await page.setViewportSize({width:action,height:480})
        else if(action)await page.keyboard.press(action)
        await page.waitForTimeout(150)
        const shot=key+'-'+states.length+'.png'
        const frames=await capture(page,out+'/'+shot,{store:out+'/frames'})
        const data=await page.evaluate(()=>{
          const boxes=[...document.querySelectorAll('.fui-MessageBar,.fui-MessageBarTitle,.fui-MessageBarBody,.fui-MessageBarActions,.fui-MessageBar svg,button')].map(n=>{
            const {x,y,width,height}=n.getBoundingClientRect(),s=getComputedStyle(n)
            return {x,y,width,height,scrollWidth:n.scrollWidth,part:n.matches('svg,button')?n.localName:n.classList[0],text:n.textContent,
              role:n.getAttribute('role'),label:document.getElementById(n.getAttribute('aria-labelledby'))?.textContent,
              color:s.color,bg:s.backgroundColor,stroke:s.borderTopColor,font:s.font,viewBox:n.getAttribute('viewBox'),d:n.querySelector('path')?.getAttribute('d')}
          })
          return {boxes,focus:document.activeElement===document.body?null:document.activeElement.textContent}
        })
        assert.equal(data.boxes.filter(b=>b.role==='group').length,update?1:[5,6].includes(states.length)?4:5)
        states.push({shot,frames,action,...data})
      }
      assert.deepEqual(errors,[])
      fs.writeFileSync(out+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      console.log(key,states.map(s=>s.focus))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
