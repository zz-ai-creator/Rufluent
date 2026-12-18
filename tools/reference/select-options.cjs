const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['select-options.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const behavior=process.argv.includes('--behavior')
  const root='../../target/select-options'
  fs.mkdirSync(root,{recursive:true})
  const attempts=behavior ? null : fs.mkdtempSync(root+'/capture-')
  if(attempts) console.log(attempts)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{},replacements:{}}
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:320,height:360},deviceScaleFactor:scale})
      const key=theme+'-'+scale
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,theme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('select')
      const trace=[]
      for(const action of ['rest','Tab','ArrowDown','End','End','Home','ArrowDown','Tab',
                           'ArrowDown','ArrowDown','Tab','End','replace','label','ArrowDown',
                           'Space','ArrowDown','Escape','Space','Home','Tab']){
        if(action==='label') await page.locator('.fui-Field__label').click()
        else if(action==='replace') await page.getByText('Replace',{exact:true}).click()
        else if(action!=='rest') await page.keyboard.press(action)
        const state=await page.evaluate(()=>({
          events:window.events,
          controls:Array.from(document.querySelectorAll('select'),el=>{
            const {x,y,width,height}=el.closest('.fui-Select').getBoundingClientRect()
            return {x,y,width,height,focused:el===document.activeElement,open:el.matches(':open'),
              value:el.value,text:el.selectedOptions[0]?.textContent,disabled:el.disabled,
              invalid:el.ariaInvalid==='true',required:el.required,
              description:(el.getAttribute('aria-describedby')||'').split(' ').filter(Boolean)
                .map(id=>document.getElementById(id).textContent).join(' ')}
          })
        }))
        assert.equal(state.controls.length,4)
        if(!behavior && [0,2,12,17].includes(trace.length)){
          state.hashes=await capture(page,attempts+'/'+key+'-'+trace.length+'.png',{store:attempts+'/frames'})
        }
        trace.push({action,...state})
      }
      report.cases[key]=trace
      const replacements=[]
      for(let i=0;i<7;i++){
        await page.getByText('Replace',{exact:true}).click()
        replacements.push(await page.evaluate(()=>({
          events:window.events, values:Array.from(document.querySelectorAll('select'),el=>el.selectedOptions[0]?.textContent)
        })))
      }
      report.replacements[key]=replacements
      await page.close()
    }
    fs.writeFileSync(behavior ? root+'/behavior.json' : attempts+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
