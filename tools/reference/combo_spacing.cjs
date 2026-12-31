const run=require('./spacing.cjs')
function inspect(){
  const box=el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    if(x<0||y<0||x+width>innerWidth||y+height>innerHeight)throw Error('Element outside viewport')
    return [x,y,width,height]
  }
  const rows=[]
  for(const el of document.querySelectorAll('.fui-Combobox,.fui-Dropdown,.fui-Listbox,.fui-OptionGroup,.fui-Option')){
    const trigger=el.querySelector('[role="combobox"]')
    const name=trigger?.getAttribute('aria-label')??el.getAttribute('aria-label')??
      el.querySelector('.fui-OptionGroup__label')?.textContent??el.textContent
    const row={name,box:box(el),direction:getComputedStyle(el).direction}
    if(trigger)row.trigger=box(trigger)
    rows.push(row)
  }
  return rows
}
const names=['Color-small','Color-medium','Color-large','Color choices','Color group','Amber','Blue','Other Color','Coral',
  'City-small','City-medium','City-large','City choices','City group','Bonn','Oslo','Other City','Paris']
run({entry:'combo_spacing.jsx',prefix:'combo-spacing',viewport:{width:648,height:528},
  ready:'.fui-OptionGroup',inspect,names}).catch(error=>{console.error(error);process.exitCode=1})
