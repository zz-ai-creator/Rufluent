const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({stdin:{contents:fs.readFileSync('gallery-controls.jsx','utf8'),loader:'jsx',resolveDir:process.cwd()},bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/gallery-controls-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      for(const actions of process.argv.includes('--actions')?[false,true]:[false]){
        const page=await browser.newPage({locale:'en-US',viewport:{width:880,height:1200},deviceScaleFactor:scale,reducedMotion:'reduce'})
        await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
        await page.evaluate(dark=>window.dark=dark,theme==='dark')
        await page.evaluate(a=>window.actions=a,actions)
        await page.addScriptTag({content:code})
        await page.waitForSelector(actions?'button#show':'#picker input')
        await page.addStyleTag({content:'input, textarea {caret-animation:manual}'})
        const cdp=await page.context().newCDPSession(page)
        for(const [id,selector,keys] of actions?['actions','initial','show','status','outline','saveName','share','overlay'].map(k=>[k,['actions','overlay'].includes(k)?null:'button#'+k,[]]):[
          ['rest',null,[]],['routed','#list [role=listbox]',['ArrowDown','Enter']],
          ['reviewers','#picker input',['ArrowDown','ArrowDown','Enter','ArrowDown','Enter']],
          ['textarea','#notes textarea',['A','Enter','B']],['search','#search input',['a']],
          ['denim','#color input',['ArrowDown','ArrowDown','ArrowDown','Enter']],['closed','#empty input',[]]
        ]){
          if(actions && id==='initial'){
            await page.keyboard.press('Tab')
            await settle(page)
          }
          if(id==='overlay'){
            await page.click('#launch')
            await page.waitForSelector('button#finish')
            await settle(page)
          }
          if(selector)await page.focus(selector)
          for(const stroke of keys){await page.keyboard.press(stroke);await settle(page)}
          const path=root+'/'+key+'-'+id
          const hashes=await capture(page,path+'.png',{store:root+'/frames',caret:'initial'})
          const cells=await page.evaluate(()=>Object.fromEntries([...document.querySelectorAll('[data-cell]')].map(parent=>{
            const n=window.actions||parent.matches('.fui-Textarea')?parent:parent.firstElementChild
            const editor=window.actions?n:parent.querySelector('input,textarea,select')||parent.querySelector('button[role=combobox],[role=listbox]')
            const row=parent.closest('[data-row]')
            const box=e=>{const {x,y,width,height}=e.getBoundingClientRect();return [x,y,width,height]}
            const style=e=>{const c=getComputedStyle(e);return [c.fontSize,c.fontWeight,c.lineHeight]}
            return [parent.id,{box:box(n),row:row&&box(row),editor:box(editor),font:style(editor),focused:editor===document.activeElement,
              disabled:!!editor.disabled,label:window.actions?n.textContent:editor.getAttribute('aria-label'),value:editor.value??editor.textContent,text:n.textContent,
              options:[...n.querySelectorAll('[role=option]')].map(e=>[e.textContent,e.getAttribute('aria-selected'),box(e)])}]
          })))
          const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored).map(n=>[n.role.value,n.name?.value])
          fs.writeFileSync(path+'.json',JSON.stringify({key,id,scale,version,layout:'gallery-rows-v1',browser:browser.version(),hashes,cells,ax}))
          console.log(key,id)
        }
        await cdp.detach()
        await page.close()
      }
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
