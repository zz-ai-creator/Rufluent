const fs=require('node:fs')
const path=require('node:path')
const assert=require('node:assert/strict')
const local=require('node:module').createRequire(path.resolve('datagrid.cjs'))
const {chromium}=local('playwright-core')
const {capture,settle}=local('./stable.cjs')
const version=local('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=local('esbuild').buildSync({entryPoints:[path.join(__dirname,'datagrid_sort.jsx')],nodePaths:[path.resolve('node_modules')],bundle:true,write:false}).outputFiles[0].text
const actions=['start','Tab','Tab','Enter','Space','ArrowRight','Space','ArrowRight','Enter','ArrowDown','ArrowUp','Home','End','Control+Home','Tab','Shift+Tab',[100,84],'down','up',[300,84],'down','up',[520,84],'down','up',[630,390],'Tab','Shift+Tab']
function verify(mode,states){
  assert.equal(states.length,actions.length)
  const columns=['File','Owner','Modified']
  const accepted=mode==='accepted'
  const rows=accepted
    ? [['Draft','Grace','Today'],['Research notes','Ada','Monday'],['Invoices','Ada','Friday']]
    : [['Draft','Ada','Today'],['Research notes','Grace','Monday'],['Invoices','Alan','Friday']]
  const focus=[null,'Before','File','File','File','Owner','Owner','Modified','Modified',accepted?'Monday':'Today',
    'Modified','File','Modified','File','After','File','File','File','File','File','Owner','Owner',
    'Owner','Modified','Modified','Modified','After','Modified']
  const requests={3:'File',4:'File',6:'Owner',18:'File',21:'Owner'}
  let current=mode==='initial'?'Owner-':mode==='locked'?'File+':'', history=''
  const indices=()=>{
    // Equal Owner values retain source order even after File was sorted.
    if(accepted&&current.startsWith('Owner'))return current==='Owner+'?[1,2,0]:[0,1,2]
    return current===''?[0,1,2]:current.endsWith('+')?[0,2,1]:[1,2,0]
  }
  const first=indices()
  for(const [i,s] of states.entries()){
    assert.deepEqual(s.action,actions[i])
    assert.equal(s.hashes.length,5)
    assert.equal(new Set(s.hashes).size,1)
    if(requests[i]){
      const col=requests[i],next=current===col+'+'?col+'-':col+'+'
      history+='['+next+']'
      if(mode!=='locked')current=next
    }
    assert.equal(s.history,'Requests '+history+'.')
    const dom=role=>s.boxes.filter(n=>n.role===role)
    const ax=role=>s.ax.filter(n=>n.role===role)
    const expectedRows=indices().map(index=>rows[index])
    assert.deepEqual(s.order,expectedRows.map(row=>row[0]))
    assert.deepEqual(s.rowIds,indices().map(id=>first.indexOf(id)))
    assert.deepEqual(dom('gridcell').map(n=>n.text),expectedRows.flat())
    assert.deepEqual(ax('gridcell').map(n=>n.name),expectedRows.flat())
    assert.deepEqual(ax('row').map(n=>n.name),[columns,...expectedRows].map(row=>row.join(' ')))
    assert.deepEqual(ax('grid').map(n=>n.name),['Files'])
    assert.equal(ax('checkbox').length+ax('radio').length,0)
    assert.deepEqual(dom('columnheader').map(n=>n.text),columns)
    assert.deepEqual(dom('columnheader').map(n=>n.sort),columns.map((name,j)=>j===2?null:
      current===name+'+'?'ascending':current===name+'-'?'descending':'none'))
    assert.deepEqual(dom('columnheader').map(n=>n.tab),[null,null,'0'])
    assert.deepEqual(dom('button').map(n=>[n.text,n.tab]),[['File','0'],['Owner','0']])
    assert.deepEqual(ax('columnheader').map(n=>[n.name,!!n.attrs.focusable]),[['File',false],['Owner',false],['Modified',true]])
    assert.deepEqual(ax('button').map(n=>n.name).sort(),['After','Before','File','Owner'])
    assert(ax('button').every(n=>n.attrs.focusable))
    const label=focus[i],role=label===null?null:i===9?'gridcell':label==='Modified'?'columnheader':'button'
    assert.deepEqual([s.focusRole,s.focus],[role,label])
    assert.deepEqual(s.ax.filter(n=>n.attrs.focused).map(n=>[n.role,n.name]),label?[[role,label]]:[])
    assert.deepEqual(s.boxes.filter(n=>n.focus).map(n=>[n.role,n.text]),!label||label==='Before'||label==='After'?[]:[[role,label]])
  }
}
async function run(){
  const mode=process.argv[2]?.slice(2) || 'default'
  assert(process.argv.length===2 || process.argv.length===3 && ['--initial','--locked','--accepted'].includes(process.argv[2]))
  const output=path.resolve(__dirname,'../../target/rust')
  fs.mkdirSync(output,{recursive:true})
  const root=fs.mkdtempSync(path.join(output,'datagrid-sort-'+mode+'-web-'))
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({offline:true,locale:'en-US',viewport:{width:640,height:420},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(params=>Object.assign(window,params),{mode,dark:theme==='dark'})
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-DataGrid')
      const cdp=await page.context().newCDPSession(page)
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='down')await page.mouse.down()
        else if(action==='up')await page.mouse.up()
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames',caret:'initial'})
        const dom=await page.evaluate(action=>{
          const grid=document.querySelector('[role=grid]')
          const boxes=[...document.querySelectorAll('[role=grid], [role=rowgroup], [role=row], [role=columnheader], [role=gridcell], [role=grid] input, [role=grid] [role=button]')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,role:el.role||el.type,cls:el.classList[0]||el.type,text:el.textContent,tab:el.getAttribute('tabindex'),
              sort:el.getAttribute('aria-sort'),color:css.color,background:css.backgroundColor,padding:css.padding,border:css.borderBottom,
              flex:css.flex,display:css.display,font:css.font,outline:css.outline,focus:document.activeElement===el}
          })
          const rows=[...grid.querySelectorAll('[role=row]')].filter(el=>el.querySelector('[role=gridcell]'))
          const order=rows.map(el=>el.querySelector('[role=gridcell]').textContent)
          window.initialRows??=rows
          const rowIds=rows.map(el=>window.initialRows.indexOf(el))
          const active=document.activeElement
          return {boxes,action,history:document.querySelector('#history').textContent,order,rowIds,
            activeLabel:active.getAttribute('aria-label')||undefined,focus:active===document.body?null:active.textContent,
            focusRole:active===document.body?null:active.role||active.tagName.toLowerCase()}
        },action)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['button','grid','rowgroup','row','columnheader','gridcell','checkbox','radio'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      verify(mode,states)
      console.log(key,'saved and verified',states.length)
      await page.close()
    }
  }finally{await browser.close()}
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1})
module.exports={verify}
