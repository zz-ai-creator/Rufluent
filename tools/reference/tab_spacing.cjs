const run=require('./spacing.cjs')
function inspect(){
  return [...document.querySelectorAll('[role="tab"]')].map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    return {name:el.getAttribute('aria-label'),box:[x,y,width,height],direction:getComputedStyle(el).direction}
  })
}
const names=['small','medium','large'].flatMap(size=>['row','column','round','stack']
  .flatMap(mode=>['Home','Files'].map(text=>[size,mode,text].join('-'))))
run({entry:'tab_spacing.jsx',prefix:'tab-spacing',viewport:{width:924,height:536},
  ready:'.fui-Tab',inspect,names}).catch(error=>{console.error(error);process.exitCode=1})
