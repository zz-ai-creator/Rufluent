const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const switchDetails=process.argv.includes('--switch-details')
const choiceDetails=switchDetails||process.argv.includes('--choice-details')
const details=choiceDetails||process.argv.includes('--details')
const multiline=process.argv.includes('--split-multiline')
const split=multiline||process.argv.includes('--split')
const links=process.argv.includes('--links')
const groups=process.argv.includes('--groups')
const motion=process.argv.includes('--switch-motion')
const switches=motion||switchDetails||process.argv.includes('--switches')
const persistChoices=process.argv.includes('--persist-choices')
const choices=persistChoices||switches||choiceDetails||process.argv.includes('--choices')
const nested=process.argv.includes('--nested')
const persist=process.argv.includes('--persist')
const version=require('@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({nodePaths:process.env.NODE_PATH?.split(require('node:path').delimiter),entryPoints:[choices?'menu_choices.jsx':'menus.jsx'],bundle:true,write:false}).outputFiles[0].text
async function itemNames(browser){
  const page=await browser.newPage()
  await page.setContent('<!doctype html><div id="app"></div>')
  await page.evaluate(()=>{window.itemNames=true})
  await page.addScriptTag({content:code})
  await page.waitForSelector('[role=menuitem]')
  await settle(page)
  const client=await page.context().newCDPSession(page)
  const {nodes}=await client.send('Accessibility.getFullAXTree')
  const names=nodes.filter(n=>n.role.value==='menuitem').map(n=>n.name.value)
  assert.deepEqual(names,['Copy To clipboard Ctrl+C','X Remove','Add','Rename'])
  await page.close()
  return names
}
const traceLayers=process.argv.includes('--trace-layers')
if(traceLayers)assert(persistChoices,'--trace-layers requires --persist-choices')
async function run(){
  const root=fs.mkdtempSync(persistChoices?'../../target/rust/menu-persist-choices-web-':persist?'../../target/rust/menu-persist-web-':multiline?'../../target/rust/menu-multiline-web-':split?'../../target/rust/menu-split-web-':links?'../../target/rust/menu-links-web-':motion?'../../target/rust/menu-switch-motion-web-':switchDetails?'../../target/rust/menu-switch-details-web-':switches?'../../target/rust/menu-switches-web-':choiceDetails?'../../target/rust/menu-choice-details-web-':details?'../../target/rust/menu-details-web-':groups?'../../target/rust/menu-groups-web-':choices?'../../target/rust/menu-choices-web-':nested?'../../target/rust/nested-menus-web-':'../../target/rust/menus-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    if(details&&!choices)fs.writeFileSync(root+'/item-names.json',JSON.stringify(await itemNames(browser)))
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({offline:true,serviceWorkers:'block',viewport:{width:400,height:320},deviceScaleFactor:scale,reducedMotion:motion?'no-preference':'reduce'})
      const trace=traceLayers?await require('./menu_layers.cjs')(page,root+'/'+key):null
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(([d,n,g,h])=>{window.dark=d;window.nested=n;window.groups=g;window.details=h},[theme==='dark',nested,groups,details])
      if(persist)await page.evaluate(()=>{window.persist=true})
      if(split)await page.evaluate(m=>{window.split=true;window.multiline=m},multiline)
      if(persistChoices)await page.evaluate(()=>{window.persistChoices=true;window.links=true})
      if(links)await page.evaluate(()=>{window.links=true})
      await page.evaluate(s=>window.switches=s,switches)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await settle(page)
      const client=await page.context().newCDPSession(page)
      async function record(name,action,curves){
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{frozen:!!curves,store:root+'/frames'})
        if(trace)await trace.record(name)
        const data=await page.evaluate(()=>{
          const measure=el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),style=getComputedStyle(el)
            const track=el.querySelector(':scope > .fui-MenuItemSwitch__switchIndicator')
            let indicator
            if(track){
              const b=track.getBoundingClientRect(),c=getComputedStyle(track),svg=track.querySelector('svg')
              indicator={x:b.x,y:b.y,width:b.width,height:b.height,color:c.color,background:c.backgroundColor,
                border:c.borderColor,margin:c.marginRight,path:svg.querySelector('path').getAttribute('d'),
                viewBox:svg.getAttribute('viewBox'),transform:getComputedStyle(svg).transform}
            }
            const splitItem=window.split&&el.parentElement?.classList.contains('fui-MenuSplitGroup')
            const before=splitItem?getComputedStyle(el,'::before'):null
            const splitStyle=splitItem?{flex:style.flex,align:style.alignSelf,gap:style.gap,
              before:[before.content,before.width,before.height,before.backgroundColor]}:undefined
            return {indicator,splitStyle,x,y,width,height,href:window.links&&el.localName==='a'?el.getAttribute('href'):undefined,name:el.getAttribute('aria-label')||document.getElementById(el.getAttribute('aria-labelledby'))?.textContent||el.textContent,
              role:el.getAttribute('role')||el.localName,disabled:el.getAttribute('aria-disabled')==='true'||!!el.disabled,
              checked:el.getAttribute('aria-checked'),expanded:el.getAttribute('aria-expanded'),hasPopup:el.getAttribute('aria-haspopup'),focusVisible:el.matches(':focus-visible'),fluentFocus:el.hasAttribute('data-fui-focus-visible'),
              slots:window.details?[...el.children].map(child=>{
                const css=getComputedStyle(child),box=child.getBoundingClientRect()
                return [child.textContent,box.x,box.y,box.width,box.height,css.color,css.font]
              }):undefined,background:style.backgroundColor,color:style.color,outline:style.outline,outlineOffset:style.outlineOffset,
              radius:style.borderRadius,padding:style.padding,font:style.font,boxShadow:style.boxShadow}
          }
          const menu=document.querySelector('[role=menu]'),button=document.querySelector('button')
          return {rows:[...document.querySelectorAll('button,[role=menu],[role=menuitem],[role=menuitemcheckbox],[role=menuitemradio],[role=separator],[role=group]')].map(measure),
            panel:menu&&measure(menu.parentElement),
            panels:[...document.querySelectorAll('[role=menu]')].map(el=>measure(el.parentElement)),
            events:window.events.slice(),expanded:button.getAttribute('aria-expanded'),
            hasPopup:button.getAttribute('aria-haspopup'),focus:document.activeElement===document.body?null:document.activeElement.getAttribute('aria-label')||document.activeElement.textContent}
        })
        if(menuOpen(data)&&!choices){
          if(split)assert.equal(await page.getByRole('group',{name:'Edit actions',exact:true}).count(),1)
          if(groups)for(const name of ['Clipboard','Organize'])assert.equal(await page.getByRole('group',{name,exact:true}).count(),1)
          for(const label of ['Copy','Paste','Delete','Rename'])assert.equal(await page.getByRole('menuitem',{name:label,exact:true}).count(),1)
        }
        // Keep the DOM label as the crop key. Read the computed name separately.
        const relations=await page.evaluate(()=>[...document.querySelectorAll('[role=menu]')].map(el=>{
          const id=el.getAttribute('aria-labelledby')
          return {region:el.getAttribute('aria-label'),id}
        }))
        const {nodes}=await client.send('Accessibility.getFullAXTree')
        const menus=nodes.filter(n=>!n.ignored&&n.role.value==='menu')
        assert.equal(menus.length,relations.length)
        for(const relation of relations){
          assert(relation.id)
          const matches=menus.filter(n=>n.properties.find(p=>p.name==='labelledby')
            ?.value.relatedNodes.some(owner=>owner.idref===relation.id))
          assert.equal(matches.length,1)
          relation.name=matches[0].name.value
          assert(relation.name)
        }
        states.push({name,action,frames,curves,relations,...data})
        if(key==='light-1')console.log(name,data.focus,data.expanded,data.events)
      }
      function menuOpen(data){return data.expanded==='true'}
      async function press(name,key){await page.keyboard.press(key);await record(name,{key})}
      async function click(name,label){
        const target=(details||multiline)&&['Paste','Delete'].includes(label)?page.getByRole('menuitem',{name:label,exact:true}):page.getByText(label,{exact:true})
        const rect=await target.first().boundingBox()
        const point=[Math.round(rect.x+rect.width/2),Math.round(rect.y+rect.height/2)]
        await page.mouse.click(...point)
        await record(name,{clickAt:point})
      }
      await record('rest',null)
      if(persist){
        for(const [phase,key] of [['tab','Tab'],['open','Enter'],['copyEnter','Enter'],['copySpace','Space'],
          ['down','ArrowDown'],['blocked','Enter'],['last','End'],['rename','Enter']])await press(phase,key)
        await click('pointer','Actions')
        await click('copyClick','Copy')
        await click('normalClose','Rename')
        await click('mode','After')
        await click('again','Actions')
        await click('keepClick','Rename')
        await press('keepSpace','Space')
        await click('closeClick','Delete')
        await click('reopen','Actions')
        await press('end','End')
        await press('keepEnter','Enter')
        await press('prev','ArrowUp')
        await press('closeEnter','Enter')
        await click('arrow','Actions')
        await press('escape','Escape')
      }else if(motion){
        await press('tab','Tab')
        await press('open','Enter')
        for(const direction of ['off','on']){
          await page.keyboard.press('Space')
          const curves=await page.evaluate(()=>{
            window.tracks=document.getAnimations().filter(a=>a instanceof CSSTransition)
            return window.tracks.map(a=>{
              a.pause()
              a.currentTime=0
              const {duration,easing}=a.effect.getTiming()
              return {property:a.transitionProperty,duration,easing}
            })
          })
          assert.equal(curves.filter(c=>c.property==='transform').length,1)
          assert(curves.every(c=>c.duration===200))
          // Wait for the compositor to commit the pause, then seek back to
          // zero from a different time so frame zero is a real seek too.
          await page.evaluate(async()=>{
            await Promise.all(window.tracks.map(a=>a.ready))
            for(const a of window.tracks)a.currentTime=100
            await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done())))
          })
          for(const ms of [0,50,100,150,200]){
            await page.evaluate(t=>{for(const a of window.tracks)a.currentTime=t},ms)
            await record(direction+ms,ms?{advanceMs:50}:{key:'Space'},curves)
          }
          await page.evaluate(()=>{for(const a of window.tracks)a.finish()})
        }
      }else if(persistChoices){
        for(const [phase,key] of [['tab','Tab'],['open','Enter'],['check','Space'],['reopen','Enter'],
          ['end','End'],['stay','Enter'],['prev','ArrowUp'],['radio','Space']])await press(phase,key)
        await click('again','View')
        await click('switch','Icons')
        await click('pointer','View')
        await click('help','Help')
        await click('done','Done')
        await press('arrow','Enter')
        await press('escape','Escape')
      }else if(choices){
        for(const [name,k] of [['tab','Tab'],['open','Enter'],['second','ArrowDown'],['both','Space'],
          ['first','ArrowUp'],['single','Enter'],['disabled','n'],['blocked','Enter'],['last','End'],
          ['choose','Enter'],['reopen','Enter'],['selected','End'],['repeat','Space'],['again','Enter'],
          ['grid','g'],['reset','Enter']]) await press(name,k)
        if(switches){
          await press('mouseOpen','Enter')
          for(const [label,phase] of [['Tags','tags'],['Icons','icons'],['Notes','notes']]){
            const box=await page.getByRole('menuitemcheckbox',{name:label,exact:true}).locator('.fui-MenuItemSwitch__switchIndicator').boundingBox()
            const point=[Math.round(box.x+box.width/2),Math.round(box.y+box.height/2)]
            await page.mouse.move(...point)
            await record(phase+'Hover',{pointerMove:point})
            await page.mouse.down()
            await record(phase+'Down',{pointerDown:point})
            await page.mouse.up()
            await record(phase+'Up',{pointerUp:point})
          }
          await press('escape','Escape')
        }
      }else if(nested){
        for(const [name,k] of [['tab','Tab'],['open','Enter'],['down','ArrowDown'],['share','ArrowDown'],['child','ArrowRight'],['link','ArrowDown'],['left','ArrowLeft'],['enter','Enter'],['escapeChild','Escape'],['right','ArrowRight'],['next','ArrowDown'],['activate','Enter']]) await press(name,k)
      }else{
        for(const [name,k] of [['tab','Tab'],['open','Enter'],['down','ArrowDown'],['last','End'],...(split?[['left','ArrowLeft'],['edge','ArrowLeft'],['right','ArrowRight'],['limit','ArrowRight']]:[]),['wrap','ArrowDown'],['back','ArrowUp'],['home','Home'],['escape','Escape'],['arrow','ArrowDown'],['choose','Enter']]) await press(name,k)
        await click('pointer','Actions')
        for(const label of ['Rename','Paste']){
          const {x,y,width,height}=await page.getByRole('menuitem',{name:label}).boundingBox()
          const point=[Math.round(x+width/2),Math.round(y+height/2)]
          await page.mouse.move(...point)
          await record('hover'+label,{pointerMove:point})
        }
        await click('disabled','Paste')
        await press('disabledEnter','Enter')
        await click('delete','Delete')
        await click('again','Actions')
        await click('outside','After')
        await press('reverse','Shift+Tab')
        await press('space','Space')
        await press('exit','Tab')
        if(links){
          await click('reopen','Actions')
          await press('first','Home')
          await press('spaceItem','Space')
          if(!await page.getByRole('menu').count())await click('cancelOpen','Actions')
          await click('cancelClick','Rename')
        }
      }
      if(trace)await trace.finish()
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,states,browser:browser.version()},null,2))
      console.log(key,'done')
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
