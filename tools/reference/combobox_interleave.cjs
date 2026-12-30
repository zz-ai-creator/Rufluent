// From tools/reference run node combobox_interleave.cjs with the pinned dependencies installed.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const ref=__dirname
const root=path.resolve(ref,'../../target/rust')
fs.mkdirSync(root,{recursive:true})
const out=fs.mkdtempSync(path.join(root,'combo-interleave-web-'))
console.log(out)
process.env.TMP=process.env.TEMP=process.env.TMPDIR=out
const {chromium}=require('playwright-core'),{settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const sha=b=>require('node:crypto').createHash('sha256').update(b).digest('hex')
const save=(name,data)=>fs.writeFileSync(path.join(out,name),JSON.stringify(data,null,2)+'\n')
const fixture=path.join(ref,'comboboxes.jsx')
const flags=new Set(process.argv.slice(2))
assert.equal(flags.size,process.argv.length-2)
for(const flag of flags) assert.ok(['--composition','--stable-children'].includes(flag))
const composition=flags.has('--composition')
const stableChildren=flags.has('--stable-children')
const source=fs.readFileSync(fixture,'utf8')
function hoistOptions(text){
 const start=text.indexOf('<Option '), end=text.indexOf('</Combobox>',start)
 assert.ok(start>0&&end>start)
 const items=text.slice(start,end).trim().split(/\r?\n/).map(line=>line.trim())
 assert.equal(items.length,4)
 for(const item of items) assert.match(item,/^<Option value="[A-D]"( disabled)?>[a-zA-Z]+<\/Option>$/)
 // Keep the original element keys and order. The fragment itself is never mounted.
 return (text.slice(0,start)+'{options}\n      '+text.slice(end))
  .replace('function Page(){','const options=(<>\n  '+items.join('\n  ')+'\n</>).props.children\nfunction Page(){')
}
const original=stableChildren?hoistOptions(source):source
const code=require('esbuild').buildSync(stableChildren?
 {stdin:{contents:original,resolveDir:ref,loader:'jsx'},bundle:true,write:false}:
 {entryPoints:[fixture],bundle:true,write:false}).outputFiles[0].text
fs.writeFileSync(path.join(out,'comboboxes.jsx'),original)
fs.copyFileSync(__filename,path.join(out,'combobox_interleave.cjs'))
fs.copyFileSync(path.join(ref,'stable.cjs'),path.join(out,'stable.cjs'))
const disabled=original.replace('<Combobox aria-label="Colors"', '<Combobox disabled aria-label="Colors"')
assert.notEqual(disabled,original)
fs.writeFileSync(path.join(out,'disabled.jsx'),disabled)
const disabledCode=require('esbuild').buildSync({stdin:{contents:disabled,resolveDir:ref,loader:'jsx'},bundle:true,write:false}).outputFiles[0].text
async function init(browser,theme,scale,disabledCase){
 const errors=[]
 const page=await browser.newPage({offline:true,locale:'en-US',viewport:{width:480,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
 page.on('pageerror',e=>errors.push(e.message))
 page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push('external request '+r.url())})
 const cdp=await page.context().newCDPSession(page)
 await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
 await page.evaluate(dark=>window.dark=dark,theme==='dark')
 await page.addScriptTag({content:disabledCase?disabledCode:code})
 await page.waitForSelector('.fui-Combobox')
 await page.addStyleTag({content:'input { caret-animation: manual }'})
 assert.equal(await page.locator('input').evaluate(n=>getComputedStyle(n).caretAnimation),'manual')
 await settle(page)
 return {page,cdp,errors}
}

const arrow=[253,88],editor=[80,88],outside=[403,394]
const a=[arrow,'down','up'],e=[editor,'down','up'],focus={focus:'Colors'}
const space=[{keyDown:'Space'},{keyUp:'Space'}],esc=[{keyDown:'Escape'},{keyUp:'Escape'}]
const pre=preedit=>({preedit}),commit=commit=>({commit}),cancel=pre('')
const selected=[focus,'ArrowDown','ArrowDown','Enter','ArrowDown',{select:[3,4]}]
const cases = composition ? {
 'empty-ime-editor':[focus,'ArrowDown',pre('b'),...e,commit('b')],
 'empty-ime-editor-after':[focus,'ArrowDown',pre('b'),...e,{focus:'After'}],
 'empty-ime-focus-after':[focus,'ArrowDown',pre('b'),{focus:'After'}],
 'typed-ime-editor-after':[focus,'b',pre('l'),...e,{focus:'After'}],
 'typed-ime-focus-after':[focus,'b',pre('l'),{focus:'After'}],
 'selected-ime-editor':[...selected,pre('e'),...e,commit('e')],
 'typed-miss-escape':[focus,'b','z',...esc],
 'empty-pre-escape':[focus,'ArrowDown',pre('b'),...esc,commit('b')],
 'selected-pre-escape':[...selected,pre('e'),...esc,commit('e')],
 'selected-change-escape':[...selected,pre('z'),...esc,commit('z')],
} : {
 'typing-arrow':[focus,'b',...a,...a,...space],
 'typing-arrow-after-nav':[focus,'b','ArrowUp',...a,...a,...space],
 'typing-key-open':[focus,'b',...a,'Enter',...space],
 'typing-editor':[focus,'b',...e,...e,...space],
 'typing-escape':[focus,'b',...esc,...a,...space],
 'typing-select':[focus,'b','Enter',...a,...space],
 'typing-arrow-blur':[focus,'b',...a,{focus:'After'},...a,...space],
 'typing-arrow-direct':[focus,'b',{click:'Open Colors'},{click:'Open Colors'},...space],
 'insert-arrow':[focus,'ArrowDown',{insert:'b'},...a,...a,...space],
 'no-typing':[...a,...a,...a,...space],
 'typed-ime-commit':[focus,'b',pre('l'),...a,commit('l')],
 'typed-ime-cancel':[focus,'b',pre('l'),...a,cancel],
 'typed-ime-reopen':[focus,'b',pre('l'),...a,...a,commit('l'),...space],
 'typed-ime-held-commit':[focus,'b',pre('l'),arrow,'down',commit('l'),'up'],
 'typed-ime-editor':[focus,'b',pre('l'),...e,commit('l')],
 'typed-ime-escape':[focus,'b',pre('l'),...esc,commit('l')],
 'typed-ime-control':[focus,'b',pre('l'),commit('l'),...a],
 'empty-ime-commit':[focus,'ArrowDown',pre('b'),...a,commit('b')],
 'empty-ime-cancel':[focus,'ArrowDown',pre('b'),...a,cancel],
 'empty-ime-reopen':[focus,'ArrowDown',pre('b'),...a,...a,commit('b'),...space],
 'empty-ime-click':[focus,'ArrowDown',pre('b'),{click:'Open Colors'},commit('b')],
 'empty-ime-control':[focus,'ArrowDown',pre('b'),commit('b'),...a],
 'selected-ime-commit':[...selected,pre('e'),...a,commit('e')],
 'selected-ime-cancel':[...selected,pre('e'),...a,cancel],
 'selected-ime-change':[...selected,pre('z'),...a,commit('e')],
 'held-arrow':['start',arrow,'down',...esc,'up'],
 'held-editor':['start',editor,'down',...esc,'up'],
 'held-editor-open':[...a,editor,'down',...esc,'up'],
 'held-arrow-close':[...a,arrow,'down',...esc,'up'],
 'held-arrow-move':['start',arrow,'down',outside,...esc,'up'],
 'escape-open-arrow':['Tab','Tab','Tab','Enter','Tab',...esc],
 'disabled-arrow':['start',...a,[244,79],'down','up',{click:'Open Colors'},...e],
 'disabled-tab':['start','Tab','Tab','Shift+Tab',...a,'Tab'],
}
save('steps.json',cases)
async function install(page){
 await page.evaluate(()=>{
   window.trace=[]
   const field=()=>document.querySelector('.fui-Combobox__input')
   const arrow=()=>document.querySelector('.fui-Combobox__expandIcon')
   window.identify=n=>{
     if(!n||n===document.body||n===document.documentElement)return null
     if(n===field())return 'Colors'
     if(n===arrow())return 'Open Colors'
     const host=n.closest?.('.fui-Combobox__expandIcon,[role=option],button')
     return host?.getAttribute('aria-label') || host?.textContent || n.classList?.[0] || n.nodeName
   }
   const types=['pointerdown','pointerup','pointercancel','mousedown','mouseup','click','dblclick','keydown','keyup','focusin','focusout','change','input','beforeinput','compositionstart','compositionupdate','compositionend']
   for(const phase of ['capture','bubble']) for(const type of types){
      document.addEventListener(type,event=>{
        window.trace.push({
         phase,type,inputType:event.inputType??null,data:event.data??null,isComposing:event.isComposing??null,
         value:field().value,selection:[field().selectionStart,field().selectionEnd],target:window.identify(event.target),targetTag:event.target.nodeName,related:window.identify(event.relatedTarget),
         key:event.key??null,pointerType:event.pointerType??null,button:event.button??null,buttons:event.buttons??null,
         detail:event.detail??null,prevented:event.defaultPrevented,cancelable:event.cancelable,trusted:event.isTrusted,
         focused:window.identify(document.activeElement),expanded:field().getAttribute('aria-expanded'),
         history:document.querySelector('#log').textContent,
        })
      },phase==='capture')
   }
 })
}
async function act(page,cdp,action){
 if(action==='start')return
 if(Array.isArray(action))return page.mouse.move(...action)
 if(action==='down'||action==='up')return page.mouse[action]()
 if(typeof action==='string')return page.keyboard.press(action)
 if(action.keyDown)return page.keyboard.down(action.keyDown)
 if(action.keyUp)return page.keyboard.up(action.keyUp)
 if(action.focus)return page.evaluate(name=>(name==='Colors'?document.querySelector('input'):[...document.querySelectorAll('button')].find(n=>n.textContent===name)).focus(),action.focus)
 if(action.select)return page.evaluate(([lo,hi])=>document.activeElement.setSelectionRange(lo,hi),action.select)
 if('preedit' in action)return cdp.send('Input.imeSetComposition',{text:action.preedit,selectionStart:action.preedit.length,selectionEnd:action.preedit.length})
 if('commit' in action||'insert' in action)return cdp.send('Input.insertText',{text:action.commit??action.insert})
 if(action.click==='Open Colors')return page.evaluate(()=>document.querySelector('.fui-Combobox__expandIcon').click())
 throw Error(JSON.stringify(action))
}
async function read(page,cdp){
 const dom=await page.evaluate(()=>{
   const node=document.querySelector('input'),arrow=document.querySelector('.fui-Combobox__expandIcon'),root=document.querySelector('.fui-Combobox')
   const all=Array.from(document.querySelectorAll('[role=option]'))
   const activeId=node.getAttribute('aria-activedescendant'),current=document.getElementById(activeId)?.textContent??null
   const boxes=[...document.querySelectorAll('.fui-Combobox,.fui-Combobox__input,.fui-Combobox__expandIcon,.fui-Listbox,.fui-Option')].map(n=>{
     const {x,y,width,height}=n.getBoundingClientRect(),style=getComputedStyle(n)
     return {x,y,width,height,cls:n.classList[0],name:n.getAttribute('aria-label'),text:n.textContent,display:style.display,visibility:style.visibility}
   }).filter(box=>box.width&&box.height)
   const attributes=n=>Object.fromEntries([...n.attributes].filter(k=>k.name.startsWith('aria-')||['role','tabindex','type','id'].includes(k.name)).map(k=>[k.name,k.value]))
   return {
     active:window.identify(document.activeElement),focusVisible:document.activeElement.matches(':focus-visible'),
     value:node.value,selection:[node.selectionStart,node.selectionEnd],expanded:node.getAttribute('aria-expanded')==='true',
     current,activeId,history:document.querySelector('#log').textContent,
     trigger:attributes(node),arrow:attributes(arrow),root:attributes(root),
     inputDisabled:node.disabled,arrowTabIndex:arrow.tabIndex,
     options:all.map(n=>[n.textContent,n.getAttribute('aria-selected')==='true']),
     rawOptions:all.map(n=>({text:n.textContent,...attributes(n)})),
     visible:all.filter(n=>n.checkVisibility({visibilityProperty:true,opacityProperty:true})&&n.getBoundingClientRect().height).map(n=>n.textContent),
     boxes,events:window.trace.splice(0),
   }
 })
 const {nodes}=await cdp.send('Accessibility.getFullAXTree')
 dom.ax=nodes.filter(n=>!n.ignored&&['combobox','listbox','option','button'].includes(n.role.value)).map(n=>({
   role:n.role.value,name:n.name?.value??null,value:n.value?.value??null,
   attrs:Object.fromEntries((n.properties??[]).map(p=>[p.name,p.value.value??p.value.relatedNodes?.map(r=>r.idref??null)??null]))
 }))
 dom.exposed=dom.ax.filter(n=>n.role==='option').map(n=>[n.name,n.attrs.selected])
 return dom
}
function check(row){
 assert.equal(row.arrow['aria-expanded'],row.trigger['aria-expanded'])
 assert.deepEqual(row.exposed,row.expanded?row.options:[])
 assert.deepEqual(row.visible,row.exposed.map(n=>n[0]))
 assert.equal(row.trigger['aria-activedescendant']??null,row.activeId)
 const targets=row.rawOptions.filter(n=>n.id===row.activeId)
 assert.equal(targets.length,row.activeId===null?0:1)
 assert.equal(targets[0]?.text??null,row.current)
 assert(row.rawOptions.every(n=>['true','false'].includes(n['aria-selected'])))
}

async function run() {
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
 try{
  assert.match(browser.version(),/^159\./)
  save('environment.json',{snapshotVersion:1,...(stableChildren?{stableChildren,sourceHash:sha(source)}:{}),version,browser:browser.version(),fixture:'comboboxes.jsx',fixtureHash:sha(original),disabledHash:sha(disabled),scriptHash:sha(fs.readFileSync(__filename)),node:process.version,
    react:require('./node_modules/react/package.json').version,combobox:require('./node_modules/@fluentui/react-combobox/package.json').version,
    offline:true,reducedMotion:'reduce',viewport:[480,520],locale:'en-US',screenshots:false})
  const jobs=[]
  const fileHash=name=>sha(fs.readFileSync(path.join(out,name)))
  let first
  for(const theme of ['light','dark'])for(const scale of [1,2]){
    const doc={theme,scale,browser:browser.version(),version,cases,states:{}}
    const name=theme+'-'+scale
    for(const [key,steps] of Object.entries(cases)){
      const disabledCase=key.startsWith('disabled-')
      const {page,cdp,errors}=await init(browser,theme,scale,disabledCase)
      try{
        await install(page)
        const states=doc.states[key]=[]
        for(const action of steps){
          await act(page,cdp,action)
          await settle(page)
          const row={action,...await read(page,cdp)}
          check(row)
          assert.equal(row.inputDisabled,disabledCase)
          states.push(row)
        }
        assert.deepEqual(errors,[])
        jobs.push({id:name+'-'+key,entry:disabledCase?'disabled.jsx':'comboboxes.jsx',
          profile:name+'.json',actions:steps,states:states.length})
        if(theme==='light'&&scale===1){
          save(name+'-'+key+'.json',states)
          console.log(key,states.at(-1).history,JSON.stringify(states.at(-1).value),states.at(-1).active)
        }
      }finally{await page.close()}
    }
    save(name+'.json',doc)
    console.log(name,Object.keys(doc.states).length,Object.values(doc.states).flat().length,sha(JSON.stringify(doc.states)))
    if(first&&JSON.stringify(first)!==JSON.stringify(doc.states))console.warn('profile differences',name)
    first??=doc.states
  }
  assert.equal(jobs.length,composition ? 40 : 132)
  assert.equal(jobs.reduce((n,job)=>n+job.states,0),composition ? 284 : 1120)
  const files=fs.readdirSync(out).filter(name=>/^(?:environment|steps|(?:light|dark)-[12])\.json$/.test(name))
  files.push('combobox_interleave.cjs','comboboxes.jsx','disabled.jsx','stable.cjs')
  save('jobs.json',{version:1,jobs,sha256:Object.fromEntries(files.sort().map(name=>[name,fileHash(name)]))})
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e.stack);process.exitCode=1})
