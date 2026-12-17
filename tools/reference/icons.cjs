const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const bundle=require('esbuild').buildSync({entryPoints:['icons.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
const dir='../../.local/m10/icons'
fs.mkdirSync(dir,{recursive:true})
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const scale of [1,2]) for(const theme of ['light','dark']){
      const page=await browser.newPage({viewport:{width:220,height:360},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:bundle})
      const buttons=page.locator('button')
      await buttons.last().waitFor()
      await page.evaluate(()=>document.fonts.ready)
      await page.waitForTimeout(300)
      const prefix=dir+'/'+theme+scale
      await page.screenshot({path:prefix+'-react.png'})
      const rows=await buttons.evaluateAll(nodes=>nodes.map(button=>{
        const icon=button.querySelector('.fui-Button__icon')
        const text=[...button.childNodes].find(child=>child.nodeType===Node.TEXT_NODE)
        const range=document.createRange()
        range.selectNodeContents(text)
        const r=range.getBoundingClientRect()
        const rect=({x,y,width,height})=>({x,y,width,height})
        return {label:button.ariaLabel,button:rect(button.getBoundingClientRect()),
                icon:rect(icon.getBoundingClientRect()),text:rect(r)}
      }))
      assert.equal(rows.length,6)
      for(let i=0;i<6;i++){
        await buttons.nth(i).click()
        await page.getByText('Count '+(i+1),{exact:true}).waitFor({timeout:2000})
      }
      fs.writeFileSync(prefix+'.json',JSON.stringify({version,browser:browser.version(),scale,theme,rows}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
