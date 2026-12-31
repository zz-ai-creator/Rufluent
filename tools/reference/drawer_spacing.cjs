const run=require('./spacing.cjs')
function inspect(){
  const nodes=[...document.querySelectorAll('.fui-FluentProvider div,h2')]
  return nodes.filter(el=>!el.children.length&&el.textContent).map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    const css=getComputedStyle(el)
    return {name:el.textContent,box:[x,y,width,height],direction:css.direction,
      fontSize:parseFloat(css.fontSize),lineHeight:parseFloat(css.lineHeight),fontWeight:Number(css.fontWeight)}
  })
}
run({entry:'drawer_spacing.jsx',prefix:'drawer-spacing',viewport:{width:360,height:452},ready:'.fui-DrawerFooter',
  inspect,names:["Back","Report","Close","Content","Save","Cancel","Standalone"]}).catch(error=>{console.error(error);process.exitCode=1})
