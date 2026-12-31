// Chrome reference for the native Rust editor content comparison.
const run = require('./spacing.cjs')
const sizes = ['small','medium','large']
const kinds = ['plain','before','after','both','disabled','search','customSearch']
function inspect() {
  function geometry(el) {
    if (!el) return null
    const {x,y,width,height} = el.getBoundingClientRect()
    const s = getComputedStyle(el)
    return {box:[x,y,width,height],start:s.paddingInlineStart,end:s.paddingInlineEnd,
      gap:s.columnGap,color:s.color,overflow:s.overflow}
  }
  return [...document.querySelectorAll('[role="group"]')].map(group=>{
    const root = group.firstElementChild
    const input = root.querySelector('input')
    const part = name=>geometry(root.querySelector('[class*="__'+name+'"]'))
    return {name:group.getAttribute('aria-label'),direction:getComputedStyle(group).direction,
      ...geometry(root),input:geometry(input),before:part('contentBefore'),after:part('contentAfter'),
      dismiss:part('dismiss'),focused:document.activeElement===input,value:input.value,disabled:input.disabled}
  })
}
async function scenario(page,states,shot,click,outside) {
  const box = async locator=>{
    const {x,y,width,height} = await locator.boundingBox()
    return [x,y,width,height]
  }
  let actions = [outside]
  for(const mode of ['standard','custom','custom-rtl','standard-rtl','restore']) {
    await shot(mode,actions,350)
    if(mode==='restore') break
    for(const size of sizes) {
      const input = page.locator('input[aria-label="'+size+'-customSearch"]')
      await shot(size+'-'+mode,click(await box(input)),350)
    }
    actions = click(await box(page.getByRole('button',{name:'Next',exact:true})))
  }
}
run({entry:'editor_content.jsx',prefix:'editor-content',viewport:{width:840,height:432},
  ready:'.fui-SearchBox',inspect,scenario,names:sizes.flatMap(size=>kinds.map(kind=>size+'-'+kind))})
  .catch(error=>{console.error(error);process.exitCode=1})
