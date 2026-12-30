const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({stdin:{contents:fs.readFileSync('gallery-panels.jsx','utf8'),loader:'jsx',resolveDir:process.cwd()},bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/gallery-panels-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({locale:'en-US',viewport:{width:1080,height:1120},deviceScaleFactor:scale,reducedMotion:'reduce'})
      const errors=[]
      page.on('pageerror',e=>errors.push(e.stack))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#projects',{timeout:3500})
      await page.waitForSelector('#calendar')
      const cdp=await page.context().newCDPSession(page)
      for(const [id,keys,names] of [
        ['rest',[],'hours limit pending budget calendar'],
        ['projects',['Tab','#projects button:has-text("Documents")','Enter','Tab','Enter'],'projects'],
        ['folders',['#folders button:has-text("Project inbox")','ArrowDown','Enter'],'folders'],
        ['delivery',['#delivery [role=columnheader]:has-text("Milestone")','ArrowDown','ArrowRight','Control+End','Space'],'delivery'],
        ['contrast',['clickContrast'],'contrast'],
        ['dialog',['#open','Enter'],'dialog'],
        ['teaching',['Escape','#guide','Enter','#teaching button:has-text("Next step")','Enter'],'teaching']
      ]){
        for(const k of keys){
          // Gallery's semantic click focuses and activates without a pointer down.
          if(k==='clickContrast')await page.locator('#contrast').evaluate(n=>{n.focus();n.click()})
          else if(k.startsWith('#'))await page.locator(k).focus({timeout:3000})
          else await page.keyboard.press(k)
          await settle(page)
        }
        // The Gallery hides the navigation when opening the grid. Keep its
        // reserved space but exclude its composited chevron from this frame.
        const hideNav=id==='delivery'?await page.addStyleTag({content:'#projects{visibility:hidden}'}):null
        const path=root+'/'+key+'-'+id
        const hashes=await capture(page,path+'.png',{store:root+'/frames'})
        const cells=await page.evaluate(names=>{
          function box(n){const {x,y,width,height}=n.getBoundingClientRect();return [x,y,width,height]}
          return Object.fromEntries(names.split(' ').map(name=>{
            const node=document.getElementById(name)
            const root=node.closest('.fui-SpinButton')||node
            const items=[root,...root.querySelectorAll('button,input,[role=gridcell],[role=columnheader]')]
              .filter(n=>n.matches('button,input,[role=gridcell],[role=columnheader]')&&n.offsetHeight)
            const bounds=box(root)
            const row=root.closest('[data-row]')
            return [name,{box:bounds,row:row&&box(row),items:items.map(n=>({
              box:box(n),text:n.getAttribute('aria-label')||n.innerText,focus:n===document.activeElement,
              disabled:!!n.disabled||n.getAttribute('aria-disabled')==='true',current:n.getAttribute('aria-current'),
              expanded:n.getAttribute('aria-expanded'),sort:n.getAttribute('aria-sort'),
              value:n.value,checked:n.type==='checkbox'?(n.indeterminate?'mixed':n.checked):null
            }))}]
          }))
        },names)
        const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored).map(n=>[n.role.value,n.name?.value])
        assert.deepEqual(errors,[])
        fs.writeFileSync(path+'.json',JSON.stringify({key,id,scale,version,layout:'gallery-rows-v1',browser:browser.version(),hashes,cells,ax}))
        if(hideNav)await hideNav.evaluate(style=>style.remove())
        console.log(key,id,await page.evaluate(()=>document.activeElement.innerText?.slice(0,18)))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
