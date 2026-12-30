const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['overlay_drawers.jsx'],bundle:true,write:false}).outputFiles[0].text
const reverse=process.argv.includes('--reverse')
const cases=reverse?{start:{}}:{start:{},end:{position:'end',size:'medium'},bottom:{position:'bottom'},large:{size:'large'},
  full:{size:'full'},rtl:{rtl:true},alias:{alias:true}}
async function run(){
  const root=fs.mkdtempSync('../../target/rust/overlay-drawers-'+(reverse?'reverse-':'web-'))
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      for(const [id,config] of Object.entries(cases)){
        const page=await browser.newPage({viewport:{width:1040,height:640},deviceScaleFactor:scale,reducedMotion:'reduce'})
        await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
        await page.evaluate(d=>window.dark=d,theme==='dark')
        await page.addScriptTag({content:code})

        await page.evaluate(args=>window.mount(...args),[id,config])
        await settle(page)
        const steps=[['tab','Tab'],['open','Enter']]
        if(id==='start')steps.push(['save','Tab'],['saved','Space'],['cancel','Tab'],['wrap','Tab'],
          ['back','Shift+Tab'],['escape','Escape'],['afterEscape','Tab'],['again',[80,48]],['close','Space'],['afterClose','Tab'],['third',[80,48]],
          ['outside',[760,320]],['next','Tab'])
        for(const [name,input] of steps){
          const action=reverse && ['afterEscape','afterClose','next'].includes(name)?'Shift+Tab':input
          if(Array.isArray(action))await page.mouse.click(...action)
          else await page.keyboard.press(action)
          const shot=key+'-'+id+'-'+name+'.png'
          const frames=await capture(page,root+'/'+shot,{store:root+'/frames'})
          const data=await page.evaluate(()=>{
            const surface=document.querySelector('.fui-OverlayDrawer')
            const rows=[...document.querySelectorAll(surface?
              '.fui-OverlayDrawer,.fui-DrawerHeader,h2,.fui-DrawerBody,.fui-DrawerFooter,.fui-OverlayDrawer button':'button')]
              .map(n=>{
                const {x,y,width,height}=n.getBoundingClientRect(),style=getComputedStyle(n)
                return {part:n.classList[0],tag:n.localName,text:n.textContent,x,y,width,height,fill:style.backgroundColor,
                  shadow:style.boxShadow,role:n.getAttribute('role'),modal:n.getAttribute('aria-modal'),
                  heading:document.getElementById(n.getAttribute('aria-labelledby'))?.textContent}
              })
            return {rows,focus:document.activeElement===document.body?null:document.activeElement.textContent,
              requests:window.requests.slice(),open:!!surface}
          })
          if(key==='light-1')console.log(id,name,data.focus,data.open,data.requests)
          if(['escape','close','outside'].includes(name))assert.equal(data.focus,null)
          if(['afterEscape','afterClose','next'].includes(name))assert.equal(data.focus,'After')
          if(name==='next')assert.deepEqual(data.requests,['escapeKeyDown','backdropClick'])
          assert.equal(data.open,!['tab','escape','close','outside','next','afterEscape','afterClose'].includes(name))
          states.push({id,name,action,shot,frames,...data})
        }
        await page.close()
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),cases,states},null,2))
      console.log(key,states.length)

    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
