const run=require('./spacing.cjs')
function inspect(){
  const rows=[]
  function record(el,name){
    const {x,y,width,height}=el.getBoundingClientRect()
    if(!width||!height||x<0||y<0||x+width>innerWidth||y+height>innerHeight)throw Error(name)
    rows.push({name,box:[x,y,width,height],direction:getComputedStyle(el).direction})
  }
  for(const el of document.querySelectorAll('th,td,[role=columnheader],[role=gridcell]')){
    const name=el.textContent.trim()
    record(el,name)
    const button=el.querySelector('[role=button]')
    if(button){
      if(el.getAttribute('aria-sort')!==(name==='File'?'ascending':'descending'))throw Error(name)
      record(button,name+'-button')
      record(button.querySelector('svg').parentElement,name+'-icon')
    }
  }
  return rows
}
const names=['File','File-button','File-icon','Owner','Notes','Ada','Title','Title-button','Title-icon','Date','Plan','Today']
run({entry:'table_spacing.jsx',prefix:'table-spacing',viewport:{width:560,height:280},
  ready:'.fui-DataGridCell',inspect,names}).catch(error=>{console.error(error);process.exitCode=1})
