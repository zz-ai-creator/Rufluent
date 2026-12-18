const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['avatar-status.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(root){
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:224,height:176},deviceScaleFactor:scale})
      page.on('pageerror',err=>console.error(err.message))
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.evaluate(v=>window.bands=v,'data:image/png;base64,'+fs.readFileSync('../../examples/avatar/assets/bands.png').toString('base64'))
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Avatar',{timeout:5000})
      await page.locator('img').evaluate(img=>img.decode())
      const states=[]
      for(const state of ['on','off','restored']){
        const hashes=await capture(page,root+'/'+key+'-'+state+'.png')
        const names=['Eli busy active',state==='off'?'Ada':'Ada busy']
        for(const name of names)assert.equal(await page.getByRole('img',{name,exact:true}).count(),1)
        const boxes=await page.locator('.fui-Avatar').evaluateAll(nodes=>nodes.map(node=>{
          const rect=el=>{
            if(!el)return null
            const {x,y,width,height}=el.getBoundingClientRect()
            return {x,y,width,height}
          }
          return {avatar:rect(node),badge:rect(node.querySelector('.fui-Avatar__badge'))}
        }))
        assert.equal(boxes.length,2)
        assert.equal(boxes[0].badge.x,boxes[0].avatar.x)
        assert.equal(boxes[1].badge===null,state==='off')
        const focus=await page.evaluate(()=>{
          const el=document.activeElement
          if(el.tagName!=='BUTTON')return null
          const {x,y,width,height}=el.getBoundingClientRect()
          const style=getComputedStyle(el)
          return {x,y,width,height,stroke:parseFloat(style.outlineWidth),offset:parseFloat(style.outlineOffset)}
        })
        states.push({state,hashes,names,boxes,focus})
        if(state==='on')await page.keyboard.press('Tab')
        assert.equal(await page.evaluate(()=>document.activeElement.textContent),'Toggle status')
        if(state!=='restored')await page.keyboard.press('Enter')
      }
      await page.keyboard.press('Tab')
      assert.equal(await page.evaluate(()=>document.activeElement.textContent),'After')
      report.cases[key]=states
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
async function verify(){
  const root='../../target/avatar-status-web'
  fs.mkdirSync(root,{recursive:true})
  fs.writeFileSync(root+'/stability.json', JSON.stringify({ok:false,pending:true}))
  const batch=fs.mkdtempSync(root+'/capture-')
  for(let i=0;i<3;i++)await run(batch+'/'+i)
  require('node:child_process').execFileSync('python',['../avatar_stability.py',batch],{stdio:'inherit'})
}
verify().catch(error=>{console.error(error);process.exitCode=1})
