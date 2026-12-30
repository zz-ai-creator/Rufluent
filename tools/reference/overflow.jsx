import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,Overflow,OverflowItem,
  OverflowDivider,OverflowReorderObserver,useOverflowMenu} from '@fluentui/react-components'

function More(){
  const {ref,isOverflowing,overflowCount}=useOverflowMenu()
  return isOverflowing?<Button style={window.vertical ? {flexShrink:0} : undefined} ref={ref}>More {overflowCount}</Button>:null
}
function Page() {
  const [size,setSize]=React.useState(0)
  const widths=window.vertical?[200,160,110,80,52,160,200]:[520,420,300,200,130,420,520]
  const [reverse,setReverse]=React.useState(false)
  const names=reverse?['Save','Copy','Edit','Undo','Redo']:['Save','Edit','Copy','Undo','Redo']
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',padding:20,flexDirection:'column',gap:16,alignItems:'flex-start'}}>
      <Button onClick={()=>setSize(i=>(i+1)%widths.length)}>Resize</Button>
      <Button onClick={()=>setReverse(v=>!v)}>Reorder</Button>
      <Overflow overflowAxis={window.vertical?'vertical':'horizontal'} overflowDirection={window.start?'start':'end'} minimumVisible={1}>
        <div id="rail" style={{display:'flex',...(window.vertical?{flexDirection:'column',height:widths[size],width:96}:{width:widths[size]}),alignItems:'center'}}>
          <OverflowReorderObserver/>
          {names.map((id,i)=><React.Fragment key={id}>
            {i===3&&<OverflowDivider groupId="history"><div id="rule" style={{width:12,height:20,flexShrink:0,background:'#888'}}/></OverflowDivider>}
            <OverflowItem id={id} pinned={id==='Save'} priority={id==='Undo'?1:0} groupId={i>=3?'history':'tools'}>
              <Button style={window.vertical ? {flexShrink:0} : undefined}>{id}</Button>
            </OverflowItem>
          </React.Fragment>)}
          <More/>
        </div>
      </Overflow>
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
