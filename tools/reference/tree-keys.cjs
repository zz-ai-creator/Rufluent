const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tree.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tree-keys-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const mode of ['--medium','--controlled']){
      const page=await browser.newPage({viewport:{width:440,height:420},reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(mode=>window.mode=mode,mode)
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=treeitem]')
      await settle(page)
      const states=[]
      await page.getByText('After',{exact:true}).focus()
      for(const key of ['Shift+Tab','ArrowUp','ArrowRight','f','d','ArrowRight','t','i','a','ArrowDown','ArrowUp','p','Tab','Shift+Tab','z','End','Tab','Shift+Tab']){
        await page.keyboard.press(key)
        await settle(page)
        const state=await page.evaluate(()=>{
          const focus=document.activeElement
          const label=node=>(node.querySelector('.fui-TreeItemLayout')||node).textContent
          return {name:focus===document.body?null:label(focus),history:document.querySelector('#history').textContent,
            tabs:[...document.querySelectorAll('[role=treeitem]')].filter(n=>n.tabIndex===0).map(label)}
        })
        states.push({key,...state})
      }
      console.log(mode,states.map(s=>s.name))
      fs.writeFileSync(root+'/'+mode.slice(2)+'.json',JSON.stringify({version,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
