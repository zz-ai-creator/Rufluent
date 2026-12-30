// Run from tools/reference. Capture three comboboxes together on each frame.
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
const crypto=require('node:crypto')
const dep=require('node:module').createRequire(path.resolve('package.json'))
const {chromium}=dep('playwright-core')
const {capture,settle}=dep('./stable.cjs')
const version=dep('./node_modules/@fluentui/react-components/package.json').version
const sha=data=>crypto.createHash('sha256').update(data).digest('hex')
const input=ext=>fs.readFileSync(path.join(__dirname,'combobox_multiple.'+ext))
const actions=JSON.parse(input('json'))
const sources=Object.fromEntries(['jsx','json','cjs'].map(k=>[k,sha(input(k))]))
const js=dep('esbuild').buildSync({stdin:{contents:input('jsx').toString(),resolveDir:process.cwd(),loader:'jsx'},bundle:true,write:false}).outputFiles[0]
function snapshot(){
  const rect=el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    const css=getComputedStyle(el)
    return {x,y,width,height,size:css.fontSize,weight:css.fontWeight,line:css.lineHeight,color:css.color,bg:css.backgroundColor}
  }
  const boxes={}
  const active=document.activeElement
  const combos=Array.from(document.querySelectorAll('.fui-Combobox'),root=>{
    const input=root.querySelector('input'),arrow=root.querySelector('[role=button]')
    const name=input.getAttribute('aria-label')
    boxes[name]=rect(root)
    boxes[name+'/editor']=rect(input)
    boxes[name+'/arrow']=rect(arrow)
    const control=input.getAttribute('aria-controls')
    const popup=document.getElementById(control)
    if(control&&!popup) throw Error('unresolved controls')
    const relation=input.getAttribute('aria-activedescendant')
    const target=document.getElementById(relation)
    if(relation&&!target) throw Error('unresolved active option')
    const expanded=input.getAttribute('aria-expanded')==='true'
    if(expanded!==!!popup) throw Error('open relation')
    if(popup) boxes[name+'/popup']=rect(popup)
    const items=popup?Array.from(popup.querySelectorAll('.fui-Option'),opt=>{
      const text=opt.textContent
      boxes[name+'/'+text]=rect(opt)
      boxes[name+'/'+text+'/mark']=rect(opt.querySelector('.fui-Option__checkIcon'))
      return {text,role:opt.getAttribute('role'),checked:opt.getAttribute('aria-checked'),disabled:opt.getAttribute('aria-disabled')==='true'}
    }):[]
    return {name,expanded,value:input.value,selection:[input.selectionStart,input.selectionEnd],
      focused:active===input,arrowFocused:active===arrow,desc:popup&&target&&popup.contains(target)?target.textContent:null,
      popup:popup?.getAttribute('role')??null,items}
  })
  const log=document.querySelector('#log'),after=document.querySelector('.fui-Button')
  boxes.History=rect(log);boxes.After=rect(after)
  return {combos,history:log.textContent,afterFocused:active===after,boxes}
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/combo-multi-web-')
  console.log(path.resolve(root))
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:848,height:312},deviceScaleFactor:scale,reducedMotion:'reduce',offline:true,serviceWorkers:'block'})
      const errors=[]
      page.on('pageerror',e=>errors.push(String(e)))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:js.text})
      await page.waitForSelector('.fui-Combobox')
      await page.addStyleTag({content:'input { caret-animation: manual }'})
      assert.equal(await page.locator('input').first().evaluate(n=>getComputedStyle(n).caretAnimation),'manual')
      const cdp=await page.context().newCDPSession(page)
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action)) await page.mouse.move(...action)
        else if(action==='pick'){await page.mouse.down();await page.mouse.up()}
        else if(action.startsWith('text:'))await page.keyboard.type(action.slice(5))
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const state=await page.evaluate(snapshot)
        assert.equal(state.combos.length,3)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['combobox','menu','listbox','option','menuitemcheckbox','button'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        let hashes
        for(let attempt=1;attempt<=8;attempt++){
          try{
            hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames',caret:'initial'})
            break
          }catch(error){
            if(attempt===8||!error.message.startsWith('Unstable Web capture:')) throw error
            console.log('Unstable frame set kept for',key,i,attempt)
            await settle(page)
          }
        }
        assert.deepEqual(await page.evaluate(snapshot),state)
        assert.deepEqual(errors,[])
        states.push({action,hashes,ax,...state})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),sources,bundle:sha(js.contents),states}))
      console.log(key,states.length,states.at(-1).history)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
