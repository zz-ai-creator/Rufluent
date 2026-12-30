import React from 'react'
import {createRoot} from 'react-dom/client'
import {AvatarGroup,AvatarGroupItem,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

const names=['Ada Lovelace','Grace Hopper','Alan Turing']
function Group({name,size,stack,rtl}){
  return <AvatarGroup aria-label={name} layout={stack?'stack':'spread'} size={size} dir={rtl?'rtl':undefined}>
    {names.map(person=><AvatarGroupItem key={person} name={person}/>)}
  </AvatarGroup>
}
function Page(){
  const [large,setLarge]=React.useState(window.initialLarge === true)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',gap:16,alignItems:'flex-start'}}>
      <Button onClick={()=>setLarge(x=>!x)}>Resize</Button>
      <Group name="Readers" size={large?64:20}/>
      <Group name="Authors"/>
      <Group name="Editors" size={large?20:64}/>
      <Group name="Review" stack size={large?56:20}/>
      <Group name="Owners" stack/>
      <Group name="Design" stack size={large?20:56}/>
      {window.localDir ? <Group name="Right to left" rtl stack size={32}/> :
        <FluentProvider dir={window.direction&&large?"ltr":"rtl"} style={{display:"flex"}}><Group name="Right to left" stack size={32}/></FluentProvider>}
      <Button>Done</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
