const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['dialogs.jsx'],bundle:true,write:false}).outputFiles[0].text
const modes={
  '':'dialogs', '--scroll':'dialog-scroll', '--resize':'dialog-resize',
  '--actions':'dialog-split', '--fluid':'dialog-fluid', '--alert':'alerts',
  '--title-action':'dialog-title', '--rtl-resize':'dialog-rtl-resize'
}
const mode=process.argv[2]||''
assert(process.argv.length<=3 && Object.hasOwn(modes,mode))
const titleAction=mode==='--title-action'
const scroll=mode==='--scroll'
const scrollSteps=['open',100,900,-1000,'Tab','Shift+Tab','Escape']
const actionLayout=mode==='--actions'?'split':mode==='--fluid'?'fluid':null
const rtl=mode==='--rtl-resize'
const resize=!!actionLayout||mode==='--resize'||rtl
const sizes=[[800,520],[600,520],[481,520],[480,520],[375,520],[240,520],[480,360],[480,359],[600,359],[800,520]]
const alertMode=mode==='--alert'
async function run(){
  const root=fs.mkdtempSync('../../target/rust/'+modes[mode]+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
    for(const height of scroll?[520,320]:[520]){
      const key=theme+'-'+scale+(scroll?'-'+height:''),states=[]
      const page=await browser.newPage({viewport:{width:800,height},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      if(rtl)await page.evaluate(()=>window.rtlDialog=true)
      await page.evaluate(([d,a,l,t,layout])=>{window.actionLayout=layout;window.titleAction=t;window.longReport=l;window.dark=d;window.modalType=a?'alert':'modal'},[theme==='dark',alertMode,scroll,titleAction,actionLayout])
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      if(resize||scroll){
        await page.keyboard.press('Tab')
        await page.keyboard.press('Enter')
      }
      for(const action of scroll?scrollSteps:resize?sizes:['rest','Tab','Enter','Tab','Tab','Shift+Tab','Escape','Enter','Enter','Open report','Save','Open report','outside',...(alertMode?['Tab','Escape']:[]),'After']){
        let point
        if(scroll&&typeof action==='number'){
          await page.mouse.move(400,height/2)
          await page.mouse.wheel(0,action)
        }else if(resize)await page.setViewportSize({width:action[0],height:action[1]})
        else if(['Open report','Save','After','outside'].includes(action)){
          if(action==='outside')point=[24,240]
          else {
            const b=await page.getByRole('button',{name:action,exact:true}).boundingBox({timeout:3000})
            point=[b.x+b.width/2,b.y+b.height/2]
          }
          await page.mouse.click(...point)
        }else if(action!=='rest'&&action!=='open') await page.keyboard.press(action)
        await page.waitForTimeout((resize||scroll)?800:500)
        await settle(page)
        const state=await page.evaluate(()=>({
          changes:window.changes,
          focus:document.activeElement===document.body?null:document.activeElement.textContent,
          items:[...document.querySelectorAll('button,.fui-DialogSurface,.fui-DialogBody,.fui-DialogTitle,.fui-DialogContent,.fui-DialogActions')].filter(e=>e.offsetWidth).map(e=>{
            const b=e.getBoundingClientRect(),s=getComputedStyle(e)
            return {name:document.getElementById(e.getAttribute('aria-labelledby'))?.textContent||e.textContent,
              scroll:[e.scrollTop,e.scrollHeight,e.clientHeight],tag:e.localName,role:e.getAttribute('role'),modal:e.getAttribute('aria-modal'),part:e.classList[0],
              bounds:[b.x,b.y,b.width,b.height],css:[s.backgroundColor,s.color,s.fontSize,s.fontWeight,s.lineHeight,s.padding,s.margin,s.gap,s.boxShadow]}
          })
        }))
        if(rtl)state.surface=await page.locator('.fui-DialogSurface').evaluate(el=>{
          const style=getComputedStyle(el)
          return {dir:style.direction,padding:[style.paddingLeft,style.paddingRight],
            borders:[style.borderLeftWidth,style.borderRightWidth]}
        })
        if(key==='light-1')console.log(action,state.focus,state.changes.at(-1),state.surface??'')
        assert.equal(state.items.some(x=>x.role===(alertMode?'alertdialog':'dialog')),scroll?action!=='Escape':resize||[2,3,4,5,7,9,11,...(alertMode?[12,13]:[])].includes(states.length))
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        states.push({action,point,...state,hashes})
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      }
      await page.close()
    }
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
