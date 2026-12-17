const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['app.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const [name,actions] of Object.entries({
      outside:['Mode','After','After'],outsidePending:['Mode','ArrowDown','After','After'],
      repeat:['Mode','Mode'],dismiss:['Mode','Escape'],commit:['Mode','ArrowDown','Enter']
    })){
      const page=await browser.newPage({viewport:{width:360,height:240}})
      await page.setContent('<body style="margin:0"><main></main><button id="after">After</button></body>')
      await page.addScriptTag({content:code})
      await page.waitForSelector('select')
      await page.evaluate(()=>{
        window.clicks=0
        document.querySelector('#after').onclick=()=>window.clicks++
      })
      const trace=report.cases[name]=[]
      for(const action of ['rest',...actions]){
        if(action==='Mode'||action==='After'){
          const box=await page.locator(action==='Mode'?'select':'#after').boundingBox()
          await page.mouse.click(box.x+box.width/2,box.y+box.height/2)
        }else if(action!=='rest') await page.keyboard.press(action)
        await page.waitForTimeout(200)
        const state=await page.evaluate(()=>{
          const select=document.querySelector('select')
          return {value:select.value,open:select.matches(':open'),events:window.events,clicks:window.clicks,
            focus:document.activeElement.getAttribute('aria-label')||document.activeElement.tagName,
            afterY:document.querySelector('#after').getBoundingClientRect().y}
        })
        trace.push({action,...state})
      }
      console.log(name,trace.map(s=>[s.open,s.value,s.focus,s.clicks,s.afterY]))
      await page.close()
    }
    fs.writeFileSync('../../catalog/popup-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
