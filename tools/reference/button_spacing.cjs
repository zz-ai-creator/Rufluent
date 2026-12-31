const run=require('./spacing.cjs')
function inspect(){
  return [...document.querySelectorAll('.column')].flatMap((col,i)=>
    [...col.querySelectorAll('button,label')].map(el=>{
      const {x,y,width,height}=el.getBoundingClientRect()
      return {name:i+'-'+(el.getAttribute('aria-label')||'Project'),box:[x,y,width,height],
        direction:getComputedStyle(el).direction}
    }))
}
const keys=['Create','Pinned','Options','View','Share','More','Home','Project']
const keyboard=process.argv.includes('--focus')?keys.slice(0,-1):null
run({entry:'button_spacing.jsx',prefix:keyboard?'button-focus':'button-spacing',keyboard,
  viewport:{width:744,height:572},ready:'.fui-Label',
  inspect,names:[0,1,2].flatMap(i=>keys.map(k=>i+'-'+k))}).catch(error=>{console.error(error);process.exitCode=1})
