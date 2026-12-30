const fs=require('node:fs')
const path=require('node:path')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({
  entryPoints:['tag-picker.jsx'],bundle:true,write:false,
  nodePaths:(process.env.NODE_PATH||'').split(path.delimiter).filter(Boolean),
}).outputFiles[0].text
// Capture TagPicker state, emitted requests and actual bubbling inputs, without screen matching.
const mode = process.argv[2] || '--all'
assert.ok(process.argv.length <= 3)
assert.ok(['--all', '--same', '--edges', '--space'].includes(mode))
const same = {}
const focus={focus:'People'}, all='Control+a', up='ArrowUp', enter='Enter'
for(const [name,actions] of Object.entries({
  control:[],key:[all,'b'],direct:[all,{insert:'b'}],
  composing:[all,{preedit:'b'},{commit:'b'}],changed:[all,{preedit:'x'},{commit:'b'}],
  different:[all,'d'],casing:[all,'B'],prefix:[all,'b','ArrowDown'],
})) same[name]=[focus,'b',up,...actions,enter]
same.partial=[focus,'b','e',up,{select:[1,2]},'e',enter]
same.hold=[focus,'b',up,all,{preedit:'d'},{commit:'d'},enter]
// Keep cancellation and opening on input without a key separate from open-list replacement.
const edges = {
  cancelled:[focus,'b',up,all,{preedit:'x'},{cancel:true},enter],
  closed:[focus,'b','Escape',all,{insert:'b'},enter],
  miss:[focus,'x',enter],
  missSame:[focus,'x',all,'x',enter],
  missUp:[focus,'x',up,all,'x',enter],
  erase:[focus,'b','Backspace',enter],
  blocked:[focus,'c',enter],
  closedControl:[focus,'b','Escape'],
  closedKey:[focus,'b','Escape','b',enter],
  closedDirect:[focus,{insert:'b'},enter],
  closedRepeat:[focus,{insert:'b'},all,{insert:'b'},enter],
  initialIme:[focus,{preedit:'b'},{commit:'b'},enter],
  initialKey:[focus,'b',enter],
  afterBlur:[focus,'b','Tab'],
  afterTag:[focus,'a',enter,'b','ArrowDown',all,'b',enter],
  spaced:[focus,'b',all,{insert:' b '},enter]
}
// A physical character, a direct insertion and an IME replacement need
// separate cases. A missing or disabled option must never select row zero.
const nav=[focus,'b',up,all]
const space={
  missInsertSpace:[...nav,{insert:'x'},'Space'],
  missInsertEnter:[...nav,{insert:'x'},enter],
  matchInsertSpace:[...nav,{insert:'d'},'Space'],
  missKeySpace:[...nav,'x','Space'],
  eraseSpace:[focus,'b','Backspace','Space'],
  arrowMissSpace:[focus,'ArrowDown',{insert:'x'},'Space'],
  arrowMatchSpace:[focus,'ArrowDown',{insert:'b'},'Space'],
  blockedSpace:[focus,'b','ArrowDown','Space'],
  navSpace:[focus,'b',up,'Space'],
  typingSpace:[focus,'b','Space'],
  typingTwoSpaces:[focus,'b','Space','Space'],
  cancelledSpace:[...nav,{preedit:'x'},{cancel:true},'Space'],
  closedMissSpace:[focus,{insert:'x'},enter,'Space'],
  closedMatchSpace:[focus,{insert:'b'},enter,'Space'],
  escapeSpace:[focus,'b','Escape','ArrowDown','Space'],
  changedSpace:[...nav,{preedit:'x'},{commit:'x'},'Space'],
  eraseNavSpace:[focus,'b',up,'Backspace','Space'],
  missNavSpace:[focus,'x','ArrowDown','Space'],
}
const cases = {'--same':same,'--edges':edges,'--all':{...same,...edges},'--space':space}[mode]
assert.equal(Object.keys(cases).length, {'--same':10,'--edges':16,'--all':26,'--space':18}[mode])

// A closed picker may retain its DOM option while dropping the AX relation.
// CDP backend IDs are only meaningful within a page, independently of HTML IDs.
async function relations(cdp,row) {
  const {root}=await cdp.send('DOM.getDocument',{depth:-1})
  const byId=new Map(), inputs=[]
  function visit(node) {
    if(node.attributes) {
      const attrs={}
      for(let i=0;i<node.attributes.length;i+=2) attrs[node.attributes[i]]=node.attributes[i+1]
      if(attrs.id) byId.set(attrs.id,node.backendNodeId)
      if(attrs.role==='combobox') inputs.push(node.backendNodeId)
    }
    for(const child of node.children??[]) visit(child)
  }
  visit(root)
  assert.equal(inputs.length,1)
  const {nodes}=await cdp.send('Accessibility.getFullAXTree')
  const exposed=id=>nodes.find(n=>n.backendDOMNodeId===id&&!n.ignored)
  const combo=exposed(inputs[0])
  assert.equal(combo?.role.value,'combobox')
  function relation(name) {
    const prop=combo.properties.find(p=>p.name===name)
    if(!prop) return null
    const links=prop.value.relatedNodes
    assert.equal(links.length,1)
    const {idref,backendDOMNodeId}=links[0]
    assert.ok(idref && exposed(backendDOMNodeId))
    assert.equal(byId.get(idref),backendDOMNodeId)
    return idref
  }
  const dom=row.dom
  dom.ariaActiveDescendantId=dom.ariaActiveDescendant===null ? null : byId.get(dom.ariaActiveDescendant)
  const ax=row.ax={activeDescendant:relation('activedescendant'),controls:relation('controls')}
  assert.equal(dom.ariaActiveDescendant!==null,row.current!==null)
  assert.equal(dom.controls!==null,row.expanded)
  assert.equal(dom.controls,ax.controls)
  assert.equal(dom.owns,dom.controls)
  assert.equal(ax.activeDescendant,row.expanded ? dom.ariaActiveDescendant : null)
  if(row.current!==null) {
    assert.ok(Number.isInteger(dom.ariaActiveDescendantId))
    assert.equal(dom.activeVisible,row.expanded)
    assert.equal(dom.activeFocused,false)
    assert.equal(!!exposed(dom.ariaActiveDescendantId),dom.activeVisible)
    if(!dom.activeVisible) {
      const {nodes:hidden}=await cdp.send('Accessibility.getPartialAXTree',{
        backendNodeId:dom.ariaActiveDescendantId,fetchRelatives:false
      })
      const target=hidden.find(n=>n.backendDOMNodeId===dom.ariaActiveDescendantId)
      assert.ok(target?.ignored && target.ignoredReasons.some(r=>r.name==='notRendered'))
    }
  }
}

async function act(page,cdp,step) {
  if(typeof step==='string') await page.keyboard.press(step)
  else if(step.focus) await page.locator('[role=combobox]').focus()
  else if(step.select) await page.evaluate(([a,b])=>document.activeElement.setSelectionRange(a,b),step.select)
  else if(step.commit || step.insert) await cdp.send('Input.insertText',{text:step.commit||step.insert})
  else if(step.preedit || step.cancel) {
    const text=step.preedit||''
    await cdp.send('Input.imeSetComposition',{text,selectionStart:text.length,selectionEnd:text.length})
  } else throw Error('Unknown command')
  await settle(page)
  const row=await page.evaluate(()=>{
    const input=document.querySelector('[role=combobox]'), a=document.activeElement
    const id=input.getAttribute('aria-activedescendant')
    const target=id===null?null:document.getElementById(id)
    return {
      dom:{ariaActiveDescendant:id,controls:input.getAttribute('aria-controls'),
        owns:input.closest('[aria-owns]')?.getAttribute('aria-owns')??null,
        activeVisible:target?.checkVisibility({checkOpacity:true,checkVisibilityCSS:true})??null,
        activeFocused:target===null?null:a===target},
      focused:a.getAttribute('aria-label')||a.textContent,
      value:input.value, selection:[input.selectionStart,input.selectionEnd],
      expanded:input.getAttribute('aria-expanded')==='true',
      current:document.getElementById(input.getAttribute('aria-activedescendant'))?.textContent??null,
      history:document.querySelector('#log').textContent,
      selected:[...document.querySelectorAll('[aria-label=Chosen] [role=option]')].map(n=>n.textContent),
      events:window.events
    }
  })
  await relations(cdp,row)
  return row
}
async function run(){
  fs.mkdirSync('../../target/rust',{recursive:true})
  const dir=fs.mkdtempSync('../../target/rust/tag-replacement-web-')
  console.log(path.resolve(dir))
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
  try {
    console.log(browser.version(),version)
    for(const theme of ['light','dark']) for(const scale of [1,2]) {
      const id=theme+'-'+scale,states={}
      for(const [name,steps] of Object.entries(cases)) {
        const page=await browser.newPage({locale:'en-US',offline:true,viewport:{width:480,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
        const errors=[]
        page.on('pageerror',e=>errors.push(String(e)))
        const cdp=await page.context().newCDPSession(page)
        await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
        await page.evaluate(dark=>{
          window.dark=dark
          window.events=[]
          for(const type of ['beforeinput','input','change','compositionstart','compositionend','keydown','keyup']){
            document.addEventListener(type,e=>{
              if(e.target.matches('[role=combobox]'))window.events.push([type,e.key??null,e.inputType??null,e.target.value,e.isComposing??null,e.defaultPrevented])
            })
          }
        },theme==='dark')
        await page.addScriptTag({content:code})
        await page.waitForSelector('[role=combobox]')
        const records=states[name]=[]
        for(const step of steps) records.push(await act(page,cdp,step))
        assert.deepEqual(errors,[])
        await page.close()
      }
      fs.writeFileSync(dir+'/'+id+'.json',JSON.stringify({version,mode,browser:browser.version(),theme,scale,cases,states},null,2))
      console.log(id,Object.keys(cases).length,Object.values(cases).flat().length)
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
