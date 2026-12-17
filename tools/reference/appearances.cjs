const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['appearances.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
const dir='../../.local/m10/appearances'
fs.mkdirSync(dir,{recursive:true})
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']){
      const page=await browser.newPage({viewport:{width:180,height:400}})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      const buttons=page.locator('button')
      await buttons.last().waitFor()
      assert.equal(await buttons.count(),8)
      const states={}
      async function capture(key){
        await page.waitForTimeout(300)
        states[key]=await buttons.evaluateAll(nodes=>nodes.map(node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          const {backgroundColor,borderColor,borderRadius,color}=getComputedStyle(node)
          return {x,y,width,height,backgroundColor,borderColor,borderRadius,color}
        }))
        await page.screenshot({path:dir+'/'+theme+'-react-'+key+'.png'})
      }
      await capture('rest')
      for(let i=0;i<5;i++){
        await buttons.nth(i).hover()
        await capture('hover'+i)
      }
      fs.writeFileSync(dir+'/'+theme+'.json',JSON.stringify({version,states,browser:browser.version()}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
