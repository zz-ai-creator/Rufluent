const run=require('./spacing.cjs')
function inspect(){
  const rows=[]
  function record(el,name){
    const {x,y,width,height}=el.getBoundingClientRect()
    if(!width||!height||x<0||y<0||x+width>innerWidth||y+height>innerHeight)throw Error(name)
    rows.push({name,box:[x,y,width,height],direction:getComputedStyle(el).direction})
  }
  for(const [i,bar] of Array.from(document.querySelectorAll('.fui-MessageBar')).entries()){
    record(bar,i+'-bar')
    const icon=bar.querySelector('.fui-MessageBar__icon')
    if(icon)record(icon,i+'-icon')
    record(bar.querySelector('.fui-MessageBarBody'),i+'-body')
    const actions=bar.querySelector('.fui-MessageBarActions')
    if(actions){
      record(actions,i+'-actions')
      for(const el of actions.querySelectorAll('button'))record(el,el.textContent)
    }
  }
  return rows
}
const names=['0-bar','0-icon','0-body','0-actions','Open','Sync','1-bar','1-icon','1-body','1-actions',
  'Review','Retry','2-bar','2-icon','2-body','3-bar','3-body']
run({entry:'message_spacing.jsx',prefix:'message-spacing',viewport:{width:560,height:376},
  ready:'.fui-MessageBarActions',inspect,names}).catch(error=>{console.error(error);process.exitCode=1})
