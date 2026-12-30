import React from 'react'
import {createRoot} from 'react-dom/client'
import {List,ListItem,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Controlled(){
  const [mode,toggle]=React.useReducer(m=>m?undefined:'multiselect','multiselect')
  const [selection,setSelection]=React.useState(['A'])
  const [log,append]=React.useReducer((old,part)=>old+part,'')
  function request(_,data){
    const next=data.selectedItems
    append('['+next.join('')+']')
    if(!next.includes('B'))setSelection(next)
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'stretch',gap:16}}>
      <Button style={{alignSelf:'flex-start'}} onClick={window.switching?toggle:undefined}>Before</Button>
      <List aria-label="Colors" selectionMode={window.switching?mode:"single"} selectedItems={selection} onSelectionChange={request}>
        <ListItem value="A">Amber</ListItem>
        <ListItem value="B">Blue</ListItem>
        <ListItem value="C">Coral</ListItem>
      </List>
      <Button style={{alignSelf:'flex-start'}}>After</Button>
      <span id="log">History {log}.</span>
    </div>
  </FluentProvider>
}

function Page(){
  const [log,add]=React.useReducer((old,change)=>old+change,'')
  const change=(_,data)=>add('['+data.selectedItems.join('')+']')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'stretch',gap:16}}>
      <Button style={{alignSelf:'flex-start'}}>Before</Button>
      <List aria-label="Notes">
        <ListItem>Draft</ListItem><ListItem>Review</ListItem>
      </List>
      <List aria-label="Folders" navigationMode="items">
        <ListItem value="inbox" onAction={()=>add('I')}>Inbox</ListItem>
        <ListItem value="sent" onAction={()=>add('S')}>Sent</ListItem>
        <ListItem value="trash" onAction={()=>add('T')}>Trash</ListItem>
      </List>
      <List aria-label="Colors" selectionMode="multiselect" defaultSelectedItems={['A']} onSelectionChange={change}>
        <ListItem value="A">Amber</ListItem>
        <ListItem value="B" disabledSelection>Blue</ListItem>
        <ListItem value="C">Coral</ListItem>
      </List>
      <Button style={{alignSelf:'flex-start'}}>After</Button>
      <span id="log">History {log}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(window.controlled?<Controlled/>:<Page/>)
