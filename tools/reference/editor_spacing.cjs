const run=require('./spacing.cjs')
function inspect(){
  return [...document.querySelectorAll('[role="group"]')].map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    return {name:el.getAttribute('aria-label'),box:[x,y,width,height],direction:getComputedStyle(el).direction}
  })
}
async function focusSearch(page,states,shot,click,outside){
  for(const state of ['custom','custom-rtl']){
    const tab=await page.getByRole('button',{name:'Next',exact:true}).boundingBox()
    const prior=click([tab.x,tab.y,tab.width,tab.height])
    await page.mouse.click(...prior[0].pointerMove)
    await page.mouse.move(...outside.pointerMove)
    await require('./stable.cjs').settle(page)
    for(const size of ['small','medium','large']){
      const target=page.locator('[aria-label="'+size+'-SearchBox"] input')
      const box=await target.boundingBox()
      const pt=[Math.round(box.x+box.width/2),Math.round(box.y+box.height/2)]
      const actions=[{pointerMove:pt},{pointerDown:pt},{pointerUp:pt},outside]
      await shot(size+'-'+state,actions,650)
      if(!await target.evaluate(el=>el===document.activeElement)) throw Error('Search target lost focus')
      if(size==='small') states.at(-1).actions=[...prior,...actions]
    }
  }
}
const keys=['Input','SearchBox','Textarea','Select']
const scenario=process.argv.includes('--focus')?focusSearch:null
run({entry:'editor_spacing.jsx',prefix:scenario?'editor-focus':'editor-spacing',scenario,
  viewport:{width:840,height:340},ready:'.fui-Select',
  inspect,names:['small','medium','large'].flatMap(s=>keys.map(k=>s+'-'+k))})
  .catch(error=>{console.error(error);process.exitCode=1})
