const run=require('./spacing.cjs')
function inspect(){
  const rows=[]
  for(const el of document.querySelectorAll('.fui-Tag,.fui-InteractionTag')){
    const name=el.querySelector('.fui-Tag__primaryText,.fui-InteractionTagPrimary__primaryText').textContent
    function record(node,suffix){
      const {x,y,width,height}=node.getBoundingClientRect()
      if(!width||!height||x<0||y<0||x+width>innerWidth||y+height>innerHeight)throw Error(name)
      rows.push({name:name+suffix,box:[x,y,width,height],direction:getComputedStyle(node).direction})
    }
    record(el,'')
    for(const [cls,part] of [['fui-InteractionTagPrimary','-primary'],['tile','-tile'],['fui-Tag__dismissIcon','-dismiss']]){
      const item=el.querySelector('.'+cls)
      if(item)record(item,part)
    }
  }
  return rows
}
const names=[...['M','S','X'].flatMap(m=>['Plain','Clear','Clear-dismiss','Icon','Icon-tile','Media',
  'Media-tile','Media-dismiss','Open','Open-primary','Open-tile','Split','Split-primary','Split-tile'].map(s=>m+' '+s)),
  'Details','Details-dismiss']
run({entry:'tag_spacing.jsx',prefix:'tag-spacing',viewport:{width:852,height:240},ready:'.fui-Tag',inspect,names})
  .catch(error=>{console.error(error);process.exitCode=1})
