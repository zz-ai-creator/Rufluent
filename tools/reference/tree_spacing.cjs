const run=require('./spacing.cjs')
function inspect(){
  const box=el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    if(x<0||y<0||x+width>innerWidth||y+height>innerHeight)throw Error('Tree row outside viewport')
    return [x,y,width,height]
  }
  return [...document.querySelectorAll('.fui-TreeItemLayout,.fui-TreeItemPersonaLayout')].map(el=>{
    const main=el.querySelector('.fui-TreeItemLayout__main,.fui-TreeItemPersonaLayout__main')
    return {name:main.textContent,box:box(el),main:box(main),direction:getComputedStyle(el).direction}
  })
}
const names=['People','Ada','Ben','Projects','Files','Archive','Library','Art','Design','Cleo','Catalog']
run({entry:'tree_spacing.jsx',prefix:'tree-spacing',viewport:{width:720,height:396},
  ready:'.fui-TreeItemPersonaLayout',inspect,names,extraModes:['levels','levels-rtl']})
  .catch(error=>{console.error(error);process.exitCode=1})
