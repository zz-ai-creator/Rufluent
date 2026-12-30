const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({stdin:{contents:fs.readFileSync(__dirname+'/edge_direction.jsx','utf8'),loader:'jsx',resolveDir:process.cwd()},bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/edge-direction-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      // Restart a whole profile if Chromium changes pixels while idle.
      // The frame store keeps every failed attempt.
      for(let attempt=1;attempt<=6;attempt++){
        const page=await browser.newPage({offline:true,viewport:{width:988,height:854},deviceScaleFactor:scale,reducedMotion:'reduce'})
        try{
          await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
          await page.evaluate(dark=>window.dark=dark,theme==='dark')
          await page.addScriptTag({content:code})
          await page.waitForSelector('.fui-TagPickerButton')
          const states=[]
          for(const direction of ['ltr','rtl','ltr']){
            if(states.length)await page.getByRole('button',{name:'Reverse',exact:true}).evaluate(el=>el.click())
            await page.waitForFunction(dir=>document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir===dir,direction)
            await page.waitForTimeout(350)
            const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{caret:"initial"})
            const groups=await page.locator('[data-column]').evaluateAll(cols=>{
              const box=e=>{
                const {x,y,width,height}=e.getBoundingClientRect()
                return {x,y,width,height}
              }
              const style=e=>{
                const s=getComputedStyle(e),p=getComputedStyle(e,'::after')
                return {kind:[...e.classList].find(c=>c.startsWith('fui-'))||e.localName,tag:e.localName,text:e.textContent,box:box(e),
                  padding:[s.paddingLeft,s.paddingRight],margin:[s.marginLeft,s.marginRight],align:s.textAlign,dir:s.direction,
                  after:[p.left,p.right,p.width,p.height],display:s.display}
              }
              return cols.map(col=>Array.from(col.querySelectorAll(':scope > .fui-Card,:scope > .fui-Listbox,:scope > .fui-Table,.fui-TagPickerControl')).map(el=>{
                const walk=document.createTreeWalker(el,NodeFilter.SHOW_TEXT), text=[]
                for(let n=walk.nextNode();n;n=walk.nextNode()){
                  const range=document.createRange()
                  range.selectNodeContents(n)
                  text.push({text:n.data,box:box(range)})
                }
                const part=e=>({...style(e),color:getComputedStyle(e).color,transform:getComputedStyle(e).transform})
                const p=getComputedStyle(el,'::after')
                return {...style(el), indicator:[p.top,p.bottom,p.backgroundColor], label:el.getAttribute('aria-label'), role:el.getAttribute('role'),
                  selected:el.getAttribute('aria-selected'), expanded:el.getAttribute('aria-expanded'), href:el.getAttribute('href'), runs:text,
                  parts:Array.from(el.querySelectorAll('*')).filter(p=>p.localName!=='path'&&getComputedStyle(p).display!=='none').map(part)}
              }))
            })
            assert.equal(groups.length,3)
            for(const [i,rows] of groups.entries()){
              assert.equal(rows.length,10,rows.map(r=>r.kind+' '+r.text))
              assert(rows.every(r=>r.dir===[direction,'ltr','rtl'][i] && r.box.y+r.box.height<=850))
            }
            states.push({direction,hashes,groups})
          }
          assert.deepEqual(states[0].groups,states[2].groups)
          fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,1))
          break
        }catch(error){
          if(attempt===6 || !error.message.startsWith('Unstable Web capture:'))throw error
          console.error(key,attempt,error.message)
        }finally{await page.close()}
      }
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
