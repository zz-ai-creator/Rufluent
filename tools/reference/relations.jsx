import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,Menu,MenuList,MenuItem,MenuPopover,MenuTrigger,Field,Checkbox,FluentProvider,webLightTheme} from '@fluentui/react-components'

window.closeLog=[]
window.closeTypes=[]
function record(name){
  return (event,data)=>{
    if(!data.open){
      window.closeLog.push(name)
      window.closeTypes.push({level:name,reason:data.type,event:event.type})
    }
  }
}
function Dynamic(){
  const [show,toggle]=React.useState(true)
  const [mounted,mount]=React.useState(true)
  return <>
    <Button onClick={()=>toggle(!show)}>Feedback</Button>
    <Button onClick={()=>mount(!mounted)}>Mount</Button>
    {mounted&&<Field label="Permissions" required={show} hint={show?'Local only':undefined}
      validationMessage={show?'Select access':undefined}><Checkbox label="Access"/></Field>}
  </>
}
function Stack(){
  return <>
    <Menu onOpenChange={record('root')}>
      <MenuTrigger disableButtonEnhancement><Button>Actions</Button></MenuTrigger>
      <MenuPopover><MenuList>
        <MenuItem>Copy</MenuItem>
        <Menu onOpenChange={record('child')}>
          <MenuTrigger disableButtonEnhancement><MenuItem>More</MenuItem></MenuTrigger>
          <MenuPopover><MenuList><MenuItem>Save</MenuItem><MenuItem>Print</MenuItem></MenuList></MenuPopover>
        </Menu>
      </MenuList></MenuPopover>
    </Menu>
    <Button>After</Button>
  </>
}
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={webLightTheme} style={{display:'flex',padding:16,gap:16}}>
    {window.dynamic?<Dynamic/>:<Stack/>}
  </FluentProvider>)
