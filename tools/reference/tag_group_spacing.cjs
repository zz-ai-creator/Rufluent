const run=require('./spacing.cjs')
function inspect(){
  return [...document.querySelectorAll('.fui-TagGroup')].map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    const style=getComputedStyle(el)
    return {name:el.getAttribute('aria-label'),box:[x,y,width,height],direction:style.direction,
      gap:[style.columnGap,style.rowGap],padding:[style.paddingTop,style.paddingBottom],
      tags:[...el.querySelectorAll('.fui-Tag')].map(tag=>{
        const r=tag.getBoundingClientRect()
        return [r.x,r.y,r.width,r.height]
      })}
  })
}
const names=['tags-extra-small','tags-small','tags-medium','picker-medium','picker-large','picker-extra-large']
run({entry:'tag_group_spacing.jsx',prefix:'tag-group-spacing',viewport:{width:612,height:488},
  ready:'.fui-TagPickerGroup',inspect,names}).catch(error=>{console.error(error);process.exitCode=1})
