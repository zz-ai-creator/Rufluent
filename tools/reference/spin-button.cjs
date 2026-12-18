const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['spin-button.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/spin-button'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:288,height:432},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-SpinButton')
      const hashes=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      const rows=await page.locator('.fui-SpinButton').evaluateAll(nodes=>nodes.map((el,index)=>{
        const rect=node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          return {x,y,width,height}
        }
        const edit=el.querySelector('input')
        const buttons=Array.from(el.querySelectorAll('button'),b=>({
          label:b.getAttribute('aria-label'),disabled:b.disabled,box:rect(b),
          icon:rect(b.querySelector('svg')),path:b.querySelector('path').getAttribute('d'),color:getComputedStyle(b).color}))
        return {...window.rows[index],box:rect(el),editor:rect(edit),value:edit.value,role:edit.getAttribute('role'),
          buttons,fill:getComputedStyle(el).backgroundColor,stroke:getComputedStyle(el,'::before').borderTopColor}
      }))
      assert.equal(rows.length,9)
      const keys=['Tab','ArrowUp','ArrowDown','PageUp','End','ArrowUp','Home','ArrowDown','PageDown','ArrowUp','Tab']
      const trace=[]
      for(const input of keys){
        await page.keyboard.press(input)
        trace.push(await page.evaluate(key=>({key,focus:document.activeElement.getAttribute('aria-label'),
          value:document.querySelector('input').value,events:window.events.slice()}),input))
      }
      const editor=page.getByRole('spinbutton',{name:'Amount'})
      const edits=[]
      for(const [text,finish] of [['3.75','Enter'],['bad','Enter'],['2','Escape'],['9','Tab']]){
        await editor.fill(text)
        await editor.press(finish)
        edits.push({text,finish,value:await editor.inputValue(),events:await page.evaluate(()=>window.events.slice())})
      }
      await page.goto("about:blank")
      await page.setContent('<body><main></main></body>')
      await page.evaluate(theme=>{window.scheme=theme;window.controlled=true},scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      const controlled=[]
      for(const action of ['Tab','ArrowUp','Tab','ArrowUp','ArrowUp','Restore','Accepted','5.25','Enter','6.25','Restore']){
        if(action==='Restore') await page.getByText('Restore',{exact:true}).click()
        else if(action==='Accepted') await page.getByRole('spinbutton',{name:action}).click()
        else if(action.includes('.')) await page.locator('input').first().fill(action)
        else await page.keyboard.press(action)
        controlled.push(await page.evaluate(action=>({
          action,events:window.events,inputs:[...document.querySelectorAll('input')].map(el=>({
            name:el.ariaLabel,value:el.value,now:Number(el.getAttribute('aria-valuenow')),focused:el===document.activeElement
          }))
        }),action))
      }
      report.cases[key]={hashes,rows,trace,edits,controlled}
      await page.close()
    }
    fs.writeFileSync('../../target/spin-button-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
