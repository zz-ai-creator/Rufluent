import React from 'react'
import {createRoot} from 'react-dom/client'
import {AvatarGroup,AvatarGroupItem,AvatarGroupPopover,Button,FluentProvider,webLightTheme,webDarkTheme,partitionAvatarGroupItems} from '@fluentui/react-components'

const members=['Ada Lovelace','Grace Hopper','Mary Jackson','Dorothy Vaughan','Alan Turing','Katherine Johnson','Charles Babbage']
const {inlineItems,overflowItems}=partitionAvatarGroupItems({items:members,maxInlineItems:4})
const member=name=><AvatarGroupItem key={name} name={name}/>
function Page(){
  const [hits,hit]=React.useReducer(n=>n+1,0)
  const [log,record]=React.useState('')
  const [open,setOpen]=React.useState(false)
  const controlled=window.controlled
  const onOpenChange=(_,data)=>{
    const code=data.open?'O':'C'
    record(log+code)
    if(log.endsWith(code))setOpen(data.open)
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button>Before</Button>
      <AvatarGroup aria-label="Reviewers" layout="stack">
        {inlineItems.map(member)}
        <AvatarGroupPopover {...(controlled?{open,onOpenChange}:window.initial?{defaultOpen:true,onOpenChange}:{})}>{overflowItems.map(member)}</AvatarGroupPopover>
      </AvatarGroup>
      <Button onClick={hit}>After</Button>
      {controlled||window.initial?<span>Log {log}.</span>:<span>Hits {hits}</span>}
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
