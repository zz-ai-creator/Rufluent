const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['contrast.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
const root='../../target/contrast'
fs.mkdirSync(root,{recursive:true})
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:360,height:328},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      await page.evaluate(()=>document.fonts.ready)
      const boxes=await page.locator('button,input,select').evaluateAll(nodes=>nodes.map(n=>{
        const {x,y,width,height}=(n.tagName==='BUTTON'?n:n.parentElement).getBoundingClientRect()
        return {name:n.getAttribute('aria-label'),x,y,width,height}
      }))
      assert.equal(boxes.length,6)
      const frames={}
      async function shot(key){
        await page.waitForTimeout(300)
        frames[key]=await require('./stable.cjs').capture(page,root+'/'+scale+'-'+key+'-web.png',{store:root+'/frames'})
      }
      await shot('rest')
      for(const name of ['Save','Name','Mode']){
        await page.keyboard.press('Tab')
        assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('aria-label')),name)
        await shot(name+'-focus')
      }
      await page.evaluate(()=>document.activeElement.blur())
      for(const name of ['Save','Name','Mode']){
        await page.getByLabel(name,{exact:true}).hover()
        await shot(name+'-hover')
        await page.mouse.down()
        await shot(name+'-press')
        await page.mouse.up()
        await page.keyboard.press('Escape')
        await page.evaluate(()=>document.activeElement.blur())
      }
      fs.writeFileSync(root+'/'+scale+'.json',JSON.stringify({version,scale,browser:browser.version(),boxes,frames}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
