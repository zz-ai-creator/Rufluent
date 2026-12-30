const assert=require('node:assert/strict')
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({
  entryPoints:['nav_drawer_direction.jsx'],bundle:true,write:false
}).outputFiles[0].text

async function observe(page,root,key,dark) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(value=>{window.dark=value},dark)
  await page.addScriptTag({content:code})
  await page.waitForSelector('.fui-NavDrawer')
  const states=[]
  for (const action of [null,'Tab','Enter','Enter','Enter','Tab','ArrowDown','End','Tab','Tab','ArrowDown','Tab']) {
    if (action) await page.keyboard.press(action)
    await settle(page)
    const state=await page.evaluate(()=>{
      function box(el) {
        const {x,y,width,height}=el.getBoundingClientRect()
        return [x,y,width,height]
      }
      function text(el) {
        const range=document.createRange()
        range.selectNodeContents(el)
        return box(range)
      }
      const drawers=Array.from(document.querySelectorAll('.fui-NavDrawer'),el=>{
        const [header,body,footer]=el.querySelectorAll('.fui-NavDrawerHeader,.fui-NavDrawerBody,.fui-NavDrawerFooter')
        const style=getComputedStyle(el)
        return {name:el.getAttribute('aria-label'),role:el.getAttribute('role'),dir:style.direction,
          box:box(el),border:[style.borderLeftWidth,style.borderRightWidth],title:header.textContent,
          titleBox:text(header),parts:[header,body,footer].map(node=>({box:box(node),padding:getComputedStyle(node).padding})),
          buttons:Array.from(el.querySelectorAll('button'),button=>({
            name:button.textContent,disabled:button.disabled,current:button.getAttribute('aria-current'),
            box:box(button),text:text(button)
          }))}
      })
      return {drawers,focus:document.activeElement===document.body?null:document.activeElement.textContent}
    })
    assert.equal(state.drawers.length,2)
    const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
    states.push({action,...state,hashes})
  }
  return states
}

async function main(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/nav-drawer-direction-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2])
    for(const motion of ['no-preference','reduce']){
      const key=[theme,scale,motion].join('-')
      const page=await browser.newPage({offline:true,deviceScaleFactor:scale,reducedMotion:motion,
        viewport:{width:644,height:324}})
      const states=await observe(page,root,key,theme==='dark')
      fs.writeFileSync(root+'/'+key+'.json',
        JSON.stringify({version,browser:browser.version(),theme,scale,motion,states},null,2))
      console.log(key,states.map(s=>s.focus).join(' '))
      await page.close()
    }
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
