const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['relations.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const cases={}
  const enter=['Tab','Enter','ArrowDown','ArrowRight']
  try{
    for(const [name,actions] of Object.entries({
      dynamic:['rest','Feedback','Mount','Mount','Feedback','Mount','Mount'],
      escape:[...enter,'Escape','Escape'],tab:[...enter,'Tab'],outside:[...enter,'outside'],sibling:[...enter,'sibling']
    })){
      const page=await browser.newPage({viewport:{width:400,height:360}})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.dynamic=v,name==='dynamic')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      cases[name]=[]
      for(const action of actions){
        if(action==='outside')await page.mouse.click(360,200)
        else if(action==='sibling'){
          const hit=await page.evaluate(()=>document.elementFromPoint(176,32).closest('button')?.innerText)
          assert.equal(hit,'After')
          await page.mouse.click(176,32)
        }
        else if(name!=='dynamic')await page.keyboard.press(action)
        else if(action!=='rest')await page.getByRole('button',{name:action}).click()
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await settle(page)
        const state=await page.evaluate(()=>{
          if(window.dynamic){
            const input=document.querySelector('input')
            if(!input)return {visible:false}
            const ids=input.getAttribute('aria-describedby')?.split(/\s+/)||[]
            return {visible:true,required:input.required,invalid:input.getAttribute('aria-invalid')==='true',
              description:ids.map(id=>document.getElementById(id).innerText.trim()).join(' '),id:input.id}
          }
          const triggers=['Actions','More'].map(label=>{
            const el=[...document.querySelectorAll('button,[role=menuitem]')].find(el=>el.innerText===label)
            if(!el)return null
            return {label,expanded:el.getAttribute('aria-expanded'),popup:el.getAttribute('aria-haspopup')}
          })
          return {triggers,focus:document.activeElement===document.body?null:document.activeElement.innerText,
            depth:document.querySelectorAll('[role=menu]').length,closed:window.closeLog,notifications:window.closeTypes}
        })
        cases[name].push({action,...state})
      }
      console.log(name,cases[name].at(-1))
      await page.close()
    }
    fs.writeFileSync('../../catalog/relations-react.json',JSON.stringify({version,browser:browser.version(),cases},null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
