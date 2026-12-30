const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const status=process.argv[2]==='--status'
assert.equal(process.argv.length,status?3:2)
const code=require('esbuild').buildSync({entryPoints:['selects.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/selects-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport:{width:272,height:540},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('select')
      if(status) await page.evaluate(()=>{
        window.selectTrace=''
        let seen=0
        for(const type of ['input','change']) document.addEventListener(type,event=>{
          if(event.target.getAttribute('aria-label')!=='Rejected') return
          for(const [type,label,value] of window.events.slice(seen)){
            if(type==='request'&&label==='Rejected') window.selectTrace+=value
          }
          seen=window.events.length
          window.selectTrace+=type==='input'?'I':'C'
        })
      })
      const states={}
      async function record(name,focus,value){
        const history=status?await page.evaluate(()=>{
          const root=document.querySelector('.fui-FluentProvider')
          let line=root.querySelector('#history')
          if(!line){
            line=document.createElement('span')
            line.id='history'
            root.appendChild(line)
          }
          line.textContent='Trace '+window.selectTrace+'|end'
          const {x,y,width,height}=line.getBoundingClientRect()
          return {text:line.textContent,x,y,width,height}
        }):undefined
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const rows=await page.locator('select').evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const style=getComputedStyle(el)
          return {label:el.getAttribute('aria-label'),value:el.value,focused:el===document.activeElement,
            disabled:el.disabled,required:el.required,invalid:el.getAttribute('aria-invalid'),
            x,y,width,height,styles:Object.fromEntries(['fontSize','lineHeight','paddingLeft','paddingRight',
              'backgroundColor','color','borderColor','borderRadius'].map(k=>[k,style[k]]))}
        }))
        assert.equal(rows.length,11)
        assert.equal(rows[4].value,'')
        assert.deepEqual(rows.filter(r=>r.focused).map(r=>[r.label,r.value]),focus?[[focus,value]]:[])
        states[name]={frames,history,rows,events:await page.evaluate(()=>window.events)}
      }
      await record('rest')
      for(const [keyName,name,focus,value] of [
        ['Tab','focus','Local','a'],['ArrowDown','skip','Local','c'],
        ['End','empty','Local',''],['Home','first','Local','a'],
        ['Tab','bound','Bound','a'],['ArrowDown','accept','Bound','c'],
        ['Tab','locked','Rejected','a'],['ArrowDown','reject','Rejected','a'],
        ['ArrowDown','retry','Rejected','a']]){
        await page.keyboard.press(keyName)
        await record(name,focus,value)
      }
      assert.deepEqual(states.retry.events,[['Local','c'],['Local',''],['Local','a'],['Bound','c'],
        ['Rejected','c'],['Rejected','c']].flatMap(([label,value])=>
        ['input','change','request'].map(type=>[type,label,value])))
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
      console.log(key)
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
