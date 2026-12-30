const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const modes = {
  wrapping: ['menu_wrapping', 8, 766],
  shortcuts: ['menu_wrapping', 8, 766],
  'bidi-shortcuts': ['menu_wrapping', 6, 766],
  subtitles: ['menu_wrapping', 7, 766],
  'button-labels': ['menu_wrapping', 7, 766],
  'expanded-buttons': ['menu_wrapping', 13, 766],
  'message-actions': ['menu_wrapping', 7, 766],
  bidi: ['menu_wrapping', 12, 766],
  indicators: ['menu_indicators', 10, 766],
  headings: ['menu_sections', 8, 868],
  sections: ['menu_sections', 13, 868],
  selectable: ['menu_sections', 8, 868],
  split: ['menu_sections', 16, 868],
  'split-links': ['menu_sections', 16, 868],
  'split-captions': ['menu_sections', 16, 868],
  triggers: ['menu_sections', 10, 868],
  'submenu-labels': ['menu_sections', 8, 868],
  marks: ['menu_sections', 12, 868],
  content: ['menu_sections', 12, 868],
  localized: ['menu_sections', 8, 868],
  'localized-focus': ['menu_sections', 8, 868],
  pointer: ['menu_sections', 12, 868],
  keyboard: ['menu_sections', 12, 868],
}
const args=process.argv.slice(2)
assert(args.length===0 || (args.length===1 && args[0].startsWith('--') && Object.hasOwn(modes,args[0].slice(2))))
const mode=args.length?args[0].slice(2):'direction'
const [suite,rowCount,width]=modes[mode]||['menu_direction',20,988]
const viewport={width,height:mode==='direction'?854:660}
const bidi=mode==='bidi', shortcuts=mode==='shortcuts', selectable=mode==='selectable'
const code=require('esbuild').buildSync({stdin:{contents:fs.readFileSync(__dirname+'/'+suite+'.jsx','utf8'),loader:'jsx',resolveDir:process.cwd()},bundle:true,write:false}).outputFiles[0].text
// Target the measured text, including a shortcut with its own hover color.
const pointerSteps = [
  null, 'reverse', [0,9,0], [0,9,1], [0,9,2], 'down', 'up',
  [0,1,0], [0,1,1], [0,8,1], [1,3,1], [2,5,0], 'outside', 'reverse',
]
async function drive(page, step, states) {
  if (!step) return null
  if (step==='reverse') {
    await page.getByRole('button',{name:'Reverse',exact:true}).evaluate(el=>el.click())
    return {click:'Reverse'}
  }
  if (step==='down' || step==='up') {
    await page.mouse[step]()
    return {[step==='down'?'pointerDown':'pointerUp']:states.at(-1).action[step==='down'?'pointerMove':'pointerDown']}
  }
  let point=[8,8]
  if (Array.isArray(step)) {
    const [column,row,run]=step
    const box=states.at(-1).groups[column][row].runs[run].box
    point=[Math.floor(box.x+box.width/2),Math.floor(box.y+box.height/2)]
  }
  await page.mouse.move(...point)
  return {pointerMove:point}
}

const keyboardSteps = ['Tab', ...Array(9).fill('ArrowDown'), 'End', 'Home',
  'Tab', 'ArrowDown', 'Tab', 'Shift+Tab', 'Shift+Tab']
// Each group ends on an item. Shift+Tab visits Language without resetting
// the menu's remembered row. Record the return before moving to another row.
const localeSteps = [
  ['Tab','Tab'], ['ArrowDown'],
  ['Shift+Tab','Enter','Tab'], ['ArrowDown'], ['ArrowDown'],
  ['Shift+Tab','Space','Tab'], ['ArrowUp'], ['ArrowUp'],
  ['Tab'], ['ArrowDown'], ['Tab'], ['Shift+Tab'], ['Shift+Tab'],
  ['Shift+Tab','Enter','Tab'], ['Home'],
]
async function run(){
  const root=fs.mkdtempSync('../../target/rust/'+'menu-'+mode+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      // Restart a whole profile if Chromium changes pixels while idle.
      // The frame store keeps every failed attempt.
      for(let attempt=1;attempt<=6;attempt++){
        const page=await browser.newPage({offline:true,viewport,deviceScaleFactor:scale,reducedMotion:'reduce'})
        try{
          await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
          const messageActions=mode==='message-actions', expandedButtons=mode==='expanded-buttons'
          const buttonLabels=mode==='button-labels'||messageActions||expandedButtons
          const localeFocus=mode==='localized-focus'
          const localized=mode==='localized'||localeFocus
          await page.evaluate(settings=>{Object.assign(window,settings)},{
            dark:theme==='dark',bidi,shortcuts,bidiShortcuts:mode==='bidi-shortcuts',
            subtitles:mode==='subtitles',buttonLabels,messageActions,expandedButtons,selectable,
            headings:mode==='headings',splitActions:mode==='split',splitLinks:mode==='split-links',
            splitCaptions:mode==='split-captions',
            triggerPairs:mode==='triggers',submenuLabels:mode==='submenu-labels',marks:mode==='marks',
            contentSlots:['content','pointer','keyboard'].includes(mode),localized
          })
          await page.addScriptTag({content:code})
          await page.waitForSelector(buttonLabels?'.fui-MenuButton':
            mode==='direction'?'.fui-MenuItemSwitch':'.fui-MenuItem__subText')
          const states=[]
          const keyboard=mode==='keyboard'
          const steps=localeFocus?localeSteps:localized?[null,'ar','he','en']:keyboard?keyboardSteps:mode==='pointer'?pointerSteps:[null,'reverse','reverse']
          const rows=page.locator('[data-column] [role^="menuitem"]')
          if(localized)await rows.evaluateAll(nodes=>{window.initialRows=nodes})
          let direction='ltr'
          if(keyboard){
            await page.keyboard.press('Tab')
            assert.equal(await page.locator('button:focus').textContent(),'Reverse')
            await page.keyboard.press('Enter')
            direction='rtl'
            await page.waitForFunction(()=>document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir==='rtl')
          }
          for(const step of steps){
            const action=localeFocus?step.map(key=>({key})):localized?null:keyboard?{key:step}:await drive(page,step,states)
            if(localeFocus){
              for(const key of step){
                if(key==='Enter'||key==='Space')assert.equal(await page.locator('button:focus').textContent(),'Language')
                await page.keyboard.press(key)
              }
              direction=states.length>=2 && states.length<13?'rtl':'ltr'
            }else if(localized && step){
              await page.getByRole('button',{name:'Language'}).evaluate(el=>el.click())
              direction=step==='en'?'ltr':'rtl'
            }
            if(keyboard)await page.keyboard.press(step)
            if(step==='reverse')direction=direction==='ltr'?'rtl':'ltr'
            await page.waitForFunction(dir=>document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir===dir,direction)
            await page.waitForTimeout(350)
            if(localized){
              assert(await rows.evaluateAll(nodes=>nodes.length===24 && nodes.every((el,i)=>el===window.initialRows[i])))
            }
            const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{caret:"initial"})
            const groups=await page.locator('[data-column]').evaluateAll((cols,mode)=>{
              const box=e=>{
                const {x,y,width,height}=e.getBoundingClientRect()
                return {x,y,width,height}
              }
              const style=e=>{
                const s=getComputedStyle(e),p=getComputedStyle(e,'::after')
                return {kind:[...e.classList].find(c=>c.startsWith('fui-'))||e.localName,tag:e.localName,text:e.textContent,box:box(e),
                  padding:[s.paddingLeft,s.paddingRight],margin:[s.marginLeft,s.marginRight],align:s.textAlign,dir:s.direction,
                  after:[p.left,p.right,p.width,p.height],display:s.display}
              }
              return cols.map(col=>Array.from(col.querySelectorAll(['sections','headings'].includes(mode)?'.fui-MenuGroupHeader,.fui-MenuDivider,[role^="menuitem"]':'.fui-MenuButton,[role^="menuitem"]')).map(el=>{
                const walk=document.createTreeWalker(el,NodeFilter.SHOW_TEXT), text=[]
                for(let n=walk.nextNode();n;n=walk.nextNode()){
                  const range=document.createRange()
                  range.selectNodeContents(n)
                  const run={text:n.data,box:box(range),lines:range.getClientRects().length}
                  if(['bidi','indicators','sections','headings','shortcuts','subtitles','button-labels','expanded-buttons','selectable','split','split-links','split-captions','triggers','submenu-labels','marks','content'].includes(mode)){
                    const style=getComputedStyle(n.parentElement)
                    run.font=[style.fontSize,style.fontWeight,style.lineHeight].map(parseFloat)
                  }
                  if(['bidi','headings','shortcuts','subtitles','button-labels','expanded-buttons','selectable','split','split-links','split-captions','triggers','submenu-labels','marks','content'].includes(mode)){
                    // Mixed-direction runs can have several fragments on one line.
                    run.fragments=Array.from(range.getClientRects(),r=>({
                      x:r.x,y:r.y,width:r.width,height:r.height
                    }))
                  }
                  text.push(run)
                }
                const part=e=>({...style(e),color:getComputedStyle(e).color,transform:getComputedStyle(e).transform})
                const group=['split','split-links','split-captions','triggers'].includes(mode)?el.closest('.fui-MenuSplitGroup'):null
                const split=group?{group:box(group),multiline:group.hasAttribute('data-multiline'),
                  alignSelf:getComputedStyle(el).alignSelf,divider:getComputedStyle(el,'::before').width}:undefined
                const trigger=['triggers','submenu-labels'].includes(mode)?{popup:el.getAttribute('aria-haspopup'),
                  expanded:el.getAttribute('aria-expanded'),disabled:el.getAttribute('aria-disabled')}:undefined
                const mark=mode==='marks'?el.querySelector('[class*="__checkmark"]'):null
                const visibility=mark?getComputedStyle(mark).visibility:undefined
                const actions=window.messageActions?style(el.closest('.fui-MessageBarActions')):undefined
                const button=window.expandedButtons?{
                  expanded:el.getAttribute('aria-expanded'),disabled:el.disabled,
                  ariaDisabled:el.getAttribute('aria-disabled'),border:parseFloat(getComputedStyle(el).borderLeftWidth),
                  background:getComputedStyle(el).backgroundColor,stroke:getComputedStyle(el).borderLeftColor,
                  color:getComputedStyle(el).color,
                }:undefined
                return {...style(el), actions, button, split, trigger, visibility, label:el.getAttribute('aria-label'), role:el.getAttribute('role'),
                  checked:el.getAttribute('aria-checked'), href:el.getAttribute('href'), runs:text,
                  parts:Array.from(el.querySelectorAll('*')).filter(p=>p.localName!=='path'&&getComputedStyle(p).display!=='none').map(part)}
              }))
            },keyboard||mode==='pointer'||localized?'content':messageActions?'button-labels':mode==='bidi-shortcuts'?'shortcuts':mode)
            assert.equal(groups.length,3)
            for(const [i,rows] of groups.entries()){
              assert.equal(rows.length,rowCount,rows.map(r=>r.kind+' '+r.text))
              assert(rows.every(r=>r.dir===[direction,'ltr','rtl'][i] && r.box.y+r.box.height<=viewport.height-4))
            }
            if(keyboard||localeFocus){
              const focus=await page.evaluate(()=>{
                const el=document.activeElement
                const index=Array.from(document.querySelectorAll('[data-column] [role^="menuitem"]')).indexOf(el)
                const ring=getComputedStyle(el,'::after')
                return {index,visible:el.hasAttribute('data-fui-focus-visible'),color:ring.borderTopColor,
                  edge:[ring.top,ring.right,ring.bottom,ring.left],width:ring.borderTopWidth}
              })
              const targets=localeFocus?[0,1,1,2,3,3,2,1,8,9,16,9,1,1,0]:[0,1,2,3,4,5,6,7,8,9,11,0,12,13,24,13,0]
              assert.equal(focus.index,targets[states.length])
              assert(focus.visible)
              assert.equal(focus.width,'2px')
              assert.deepEqual(focus.edge,Array(4).fill('-2px'))
              states.push({direction,hashes,groups,action,focus})
            }else if(mode==='pointer'){
              const hit=await page.locator('[data-column]').evaluateAll(cols=>cols.map(col=>
                Array.from(col.querySelectorAll('[role^="menuitem"]'),el=>({
                  hover:el.matches(':hover'),active:el.matches(':active'),
                  color:getComputedStyle(el).color,background:getComputedStyle(el).backgroundColor,
                }))))
              const target=typeof step==='string' && (step==='down'||step==='up')?[0,9]:step
              hit.forEach((column,j)=>column.forEach((state,k)=>{
                const over=Array.isArray(target)&&j===target[0]&&k===target[1]
                assert.equal(state.hover,over)
                assert.equal(state.active,over&&step==='down')
              }))
              states.push({direction,hashes,groups,action,hit})
            }else states.push({direction,hashes,groups})
          }
          assert.deepEqual(states[0].groups,states.at(-1).groups)
          fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,1))
          break
        }catch(error){
          if(attempt===6 || !error.message.startsWith('Unstable Web capture:'))throw error
          console.error(key,attempt,error.message)
        }finally{await page.close()}
      }
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
