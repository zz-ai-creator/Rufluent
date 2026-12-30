const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['cards.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/cards-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:400,height:620},deviceScaleFactor:scale,reducedMotion:'reduce'})
      const cdp=await page.context().newCDPSession(page)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      for(const action of ['rest','Tab','Enter','Tab','Space','Tab','Enter','Tab','Tab','Space','Tab','Enter','Shift+Tab','click3']){
        let point
        if(action==='click3'){
          const b=await page.locator('button').nth(3).boundingBox()
          point=[Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)]
          await page.mouse.click(...point)
        }else if(action!=='rest') await page.keyboard.press(action)
        await settle(page)
        const state=await page.evaluate(()=>{
          const box=e=>{const b=e.getBoundingClientRect();return [b.x,b.y,b.width,b.height]}
          const boxes=selector=>Array.from(document.querySelectorAll(selector),box)
          return {history:document.querySelector('#history').textContent,
            items:[...document.querySelectorAll('.fui-Card,button')].map(e=>({
              name:e.getAttribute('aria-label')||e.textContent,bounds:box(e),focused:document.activeElement===e,
              role:e.getAttribute('role')||e.localName
            })),preview:boxes('.fui-CardPreview'),logo:boxes('.fui-CardPreview__logo'),
            headers:boxes('.fui-CardHeader'),footers:boxes('.fui-CardFooter'),
            text:[...document.querySelectorAll('.fui-CardHeader span')].filter(e=>!e.children.length&&!e.closest('button')).map(e=>[e.textContent,box(e)])}
        })
        const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored&&['group','button'].includes(n.role.value))
        for(const item of state.items){
          const node=ax.find(n=>n.name.value===item.name)
          assert.equal(node.role.value,item.role)
          assert.equal(node.properties.some(p=>p.name==='focused'&&p.value.value),item.focused)
        }
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        states.push({action,point,...state,hashes})
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      }
      console.log(key,states.at(-1).history)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
