import React from 'react'
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {Button,Drawer,DrawerBody,DrawerFooter,DrawerHeader,DrawerHeaderTitle,
  FluentProvider,OverlayDrawer,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Example({position,size,rtl,alias,gallery}){
  const [open,setOpen]=React.useState(false)
  const [saved,save]=React.useState(0)
  const Panel=alias?Drawer:OverlayDrawer
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'}
      style={{height:'100vh',boxSizing:'border-box',display:'flex',gap:12,padding:32,alignItems:'flex-start'}}>
    <Button onClick={()=>setOpen(true)}>Open</Button>
    {!gallery && <Button>After</Button>}
    <Panel open={open} position={position} size={size}
        onOpenChange={(_,d)=>{window.requests.push(d.type);setOpen(d.open)}}>
      <DrawerHeader>
        <DrawerHeaderTitle action={<Button appearance="subtle" onClick={()=>setOpen(false)}>Close</Button>}>
          Report
        </DrawerHeaderTitle>
      </DrawerHeader>
      <DrawerBody><div>Saved {saved}</div></DrawerBody>
      <DrawerFooter>
        <Button appearance="primary" onClick={()=>save(v=>v+1)}>Save</Button>
        <Button onClick={()=>setOpen(false)}>Cancel</Button>
      </DrawerFooter>
    </Panel>
    {gallery && <><Button>Back to cards</Button><Button>View notifications</Button></>}
  </FluentProvider>
}
const root=createRoot(document.getElementById('app'))
window.mount=(id,props)=>{
  window.requests=[]
  flushSync(()=>root.render(<Example key={id} {...props}/>))
}
