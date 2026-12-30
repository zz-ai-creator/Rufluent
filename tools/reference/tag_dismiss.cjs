// Record each key on a fresh controlled picker, with and without parent writeback.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['tag-picker.jsx'],bundle:true,write:false}).outputFiles[0].text

async function sample(page,initial,locked,i,key){
  await page.goto('about:blank')
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(({initial,locked})=>Object.assign(window,{initial,locked}),{initial,locked})
  await page.addScriptTag({content:code})
  await page.waitForSelector('input')
  await settle(page)
  await page.locator('input').focus()
  for(let j=initial.length;j>i;j--)await page.keyboard.press('ArrowLeft')
  const before=await page.evaluate(()=>{
    window.events=[]
    window.label=node=>node.tagName==='INPUT'?node.getAttribute('aria-label'):node.textContent
    for(const name of ['click','keydown','keyup','focusin','focusout']){
      document.addEventListener(name,e=>window.events.push([name,window.label(e.target),e.defaultPrevented]))
    }
    return window.label(document.activeElement)
  })
  assert.equal(before,initial[i])
  await page.keyboard.press(key)
  await settle(page)
  const state=await page.evaluate(()=>({
    focus:window.label(document.activeElement),events:window.events,
    history:document.querySelector('#log').textContent,
    selected:[...document.querySelectorAll('[aria-label="Chosen"] [role=option]')].map(window.label)
  }))
  assert.deepEqual(state.selected,locked?initial:initial.filter((_,j)=>j!==i))
  return {locked,n:initial.length,i,key,before,...state}
}

async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/tag-dismiss-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage({offline:true,viewport:{width:480,height:520},reducedMotion:'reduce'})
    const records=[]
    for(const locked of [false,true])for(const n of [1,3])for(let i=n-1;i>=0;i--){
      for(const key of ['Delete','Backspace','Enter','Space']){
        const initial=['Ada','Ben','Drew'].slice(0,n)
        const record=await sample(page,initial,locked,i,key)
        assert.deepEqual(await sample(page,initial,locked,i,key),record)
        records.push(record)
      }
    }
    fs.writeFileSync(root+'/records.json',JSON.stringify({version,browser:browser.version(),records},null,2))
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
