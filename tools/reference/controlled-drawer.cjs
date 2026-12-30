const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const from = require('node:module').createRequire(path.resolve('package.json'))
const { chromium } = from('playwright-core')
const { capture, settle } = from('./stable.cjs')
const version = from('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = from('esbuild').buildSync({stdin:{contents:fs.readFileSync(path.join(__dirname,'controlled-drawer.jsx'),'utf8'),loader:'jsx',resolveDir:process.cwd()},bundle:true,write:false}).outputFiles[0].text
const actions = JSON.parse(fs.readFileSync('../../examples/drawers/controlled.json')).filter(a=>!Object.keys(a)[0].startsWith("assert"))
async function main(){
  const root=fs.mkdtempSync('../../target/rust/controlled-drawer-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:1040,height:640},deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      page.setDefaultTimeout(5000)
      const errors=[]
      page.on('request',request=>{if(/^https?:/.test(request.url())) errors.push(request.url())})
      page.on('pageerror',e=>errors.push(e.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(t=>window.dark=t==='dark',theme)
      await page.addScriptTag({content:code})
      await page.getByRole('button',{name:'Open'}).waitFor()
      const states=[]
      for(const action of [null,...actions]){
        if(action?.key) await page.keyboard.press(action.key)
        if(action?.click) await page.getByRole('button',{name:action.click,exact:true}).click()
        if(action?.pointerMove) await page.mouse.move(...action.pointerMove)
        if(action?.pointerDown) await page.mouse.down()
        if(action?.pointerUp) await page.mouse.up()
        await settle(page)
        // The focus trap can temporarily hide its siblings from the accessibility tree on close.
        const expanded=await page.locator('.fui-OverlayDrawer').count()>0
        await page.getByRole('button',{name:expanded?'Close':'Open',exact:true}).waitFor()
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
        const state=await page.evaluate(()=>{
          const panel=document.querySelector('.fui-OverlayDrawer')
          const title=panel && document.getElementById(panel.getAttribute('aria-labelledby'))
          const boxes=[...document.querySelectorAll(panel
            ? '.fui-OverlayDrawer,.fui-DrawerHeader,h2,.fui-DrawerBody,.fui-DrawerFooter,.fui-OverlayDrawer button'
            : 'button')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            const style=getComputedStyle(el)
            const role=el.getAttribute('role')||el.localName
            const name=el===panel ? title?.textContent : el===title || role==='button'
              ? el.textContent.trim() : el.classList[0]
            return {name,x,y,width,height,role,tag:el.localName,part:el.classList[0],
                    modal:el.getAttribute('aria-modal'),labelledBy:el.getAttribute('aria-labelledby'),
                    id:el.id,fontSize:style.fontSize,fontWeight:style.fontWeight,
                    lineHeight:style.lineHeight,fill:style.backgroundColor,color:style.color}
          })
          const focus=document.activeElement
          return {boxes,open:!!panel,history:panel?.querySelector('.fui-DrawerBody').innerText||null,
                  focus:focus===document.body?null:focus.innerText.trim(),focusTag:focus.localName,requests:window.requests}
        })
        assert.deepEqual(errors,[])
        assert.equal(state.focusTag,state.focus===null?'body':'button')
        assert.equal(state.open,state.history!==null)
        if(state.open){
          assert.equal(await page.getByRole('dialog',{name:'Report',exact:true}).count(),1)
          assert.equal(await page.getByRole('heading',{name:'Report',level:2,exact:true}).count(),1)
          const panel=state.boxes.find(el=>el.role==='dialog')
          const title=state.boxes.find(el=>el.tag==='h2')
          assert.equal(panel.modal,'true')
          assert.equal(panel.name,'Report')
          assert.ok(title.id && panel.labelledBy===title.id)
          assert.equal(state.boxes.length,8)
        }else assert.equal(state.boxes.length,2)
        for(const button of state.boxes.filter(b=>b.tag==='button')){
          assert.equal(await page.getByRole('button',{name:button.name,exact:true}).count(),1)
        }
        states.push({action,...state,hashes})
        console.log(key,states.length,state.history,state.focus)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      await page.close()
    }
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
