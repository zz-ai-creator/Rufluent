const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['inputs.jsx'],bundle:true,minify:true,write:false}).outputFiles[0].text
const history=process.argv.includes('--history')
const multiline=process.argv.includes('--textarea')
const selector=multiline?'textarea':'input'
const height=multiline?660:560
const probes=multiline?['Normal4','Normal7','Normal9']:['Normal5','Normal9','Normal11']
async function run(){
  const root = fs.mkdtempSync('../../target/rust/'+selector+'s-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:720,height},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(flags=>Object.assign(window,flags),{dark:theme==='dark',multiline})
      await page.addScriptTag({content:code})
      await page.waitForSelector(selector)
      await page.evaluate(()=>{
        for(const element of document.querySelectorAll(window.multiline?'textarea':'input')){
          for(const type of ['input','change']) element.addEventListener(type,event=>{
            window.eventTrace.push({
              listener:'DOM', type:event.type, interface:event.constructor.name,
              target:event.target.getAttribute('aria-label'),
              currentTarget:event.currentTarget.getAttribute('aria-label'),
              value:event.target.value, bubbles:event.bubbles, cancelable:event.cancelable,
              inputType:event.inputType, data:event.data, composing:event.isComposing
            })
          })
        }
      })
      const states={}
      async function record(name){
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const state=await page.evaluate(()=>({
          focus:document.activeElement.getAttribute('aria-label'),
          events:window.events,
          trace:window.eventTrace,
          rows:Array.from(document.querySelectorAll(window.multiline?'textarea':'input'),el=>{
            const {padding,color,fontSize,fontWeight,lineHeight}=getComputedStyle(el)
            const {backgroundColor,borderTop,borderBottom,borderRadius}=getComputedStyle(el.parentElement)
            const rect=node=>{const {x,y,width,height}=node.getBoundingClientRect();return {x,y,width,height}}
            return {label:el.getAttribute('aria-label'),disabled:el.disabled,readOnly:el.readOnly,
              invalid:el.getAttribute('aria-invalid')==='true',placeholder:el.placeholder,value:el.value,
              root:rect(el.parentElement),editor:rect(el),color,placeholderColor:getComputedStyle(el,'::placeholder').color,
              padding,fontSize,fontWeight,lineHeight,backgroundColor,borderTop,borderBottom,borderRadius}
          })
        }))
        assert.equal(state.rows.length,multiline?36:48)
        assert(state.rows.every(r=>r.root.y+r.root.height<=height))
        if(history){
          const output=await page.locator('output').evaluate(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {text:el.textContent,x,y,width,height}
          })
          assert.equal(output.text,state.events.map(([,value])=>value.replaceAll('\n','/')+'|').join(''))
          if(output.text){
            assert(output.width>0 && output.height>0 && output.x>=0 && output.y>=0)
            assert(output.x+output.width<=720 && output.y+output.height<=height)
            state.history=output
          }
        }
        states[name]={frames,...state}
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),...(history?{history:true}:{}),states},null,2))
      }
      await record('rest')
      await page.keyboard.press('Tab')
      await page.keyboard.type('A')
      if(multiline) await page.keyboard.press('Enter')
      await page.keyboard.type('B')
      await record('edit')
      await page.keyboard.press('Tab')
      await page.keyboard.type('x')
      await record('locked')
      await page.keyboard.press('Tab')
      await record('invalid')
      for(const label of probes){
        await page.getByLabel(label,{exact:true}).click()
        await page.keyboard.type('F')
        await record(label)
      }
      const expected=[]
      const input=(target,value,data)=>{
        const fields={target,currentTarget:target,value,inputType:data===null?'insertLineBreak':'insertText',data,composing:false}
        expected.push({listener:'DOM',type:'input',interface:'InputEvent',bubbles:true,cancelable:false,...fields},
          {listener:'onChange',type:'change',nativeType:'input',payload:value,...fields})
      }
      const commit=(target,value)=>expected.push({listener:'DOM',type:'change',interface:'Event',inputType:undefined,data:undefined,composing:undefined,
        target,currentTarget:target,value,bubbles:true,cancelable:false})
      input('Normal1','A','A')
      if(multiline) input('Normal1','A\n',null)
      const edited=multiline?'A\nB':'AB'
      input('Normal1',edited,'B')
      assert.deepEqual(states.edit.trace,expected)
      commit('Normal1',edited)
      assert.deepEqual(states.locked.trace,expected)
      assert.deepEqual(states.invalid.trace,expected)
      for(const label of probes){
        input(label,'F','F')
        assert.deepEqual(states[label].trace,expected)
        commit(label,'F')
      }
      await page.keyboard.press('Tab')
      const observed=await page.evaluate(()=>window.eventTrace)
      assert.deepEqual(observed,expected)
      fs.writeFileSync(root+'/'+key+'-events.json',JSON.stringify(observed,null,2))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
