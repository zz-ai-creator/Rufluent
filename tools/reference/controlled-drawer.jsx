import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,Drawer,DrawerBody,DrawerFooter,DrawerHeader,DrawerHeaderTitle,
  FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Example(){
  const [open,setOpen]=React.useState(false)
  const [allow,setAllow]=React.useState(false)
  const [history,record]=React.useReducer((value,type)=>value+'-'+({
    escapeKeyDown:'E',backdropClick:'B'
  }[type]||'?'),'')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{height:'100vh',boxSizing:'border-box',display:'flex',gap:12,padding:32,alignItems:'flex-start'}}>
    <Button onClick={()=>setOpen(true)}>Open</Button>
    <Button>After</Button>
    <Drawer open={open} onOpenChange={(_,data)=>{
      record(data.type)
      window.requests.push([data.type,data.open])
      if(allow) setOpen(data.open)
    }}>
      <DrawerHeader>
        <DrawerHeaderTitle action={<Button appearance="subtle" onClick={()=>setOpen(false)}>Close</Button>}>
          Report
        </DrawerHeaderTitle>
      </DrawerHeader>
      <DrawerBody><div>History {history}.</div></DrawerBody>
      <DrawerFooter>
        <Button appearance="primary" onClick={()=>setAllow(true)}>Allow</Button>
        <Button onClick={()=>setOpen(false)}>Cancel</Button>
      </DrawerFooter>
    </Drawer>
  </FluentProvider>
}
window.requests=[]
createRoot(document.getElementById('app')).render(<Example/>)
