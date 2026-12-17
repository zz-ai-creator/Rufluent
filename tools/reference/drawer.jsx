import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,Drawer,DrawerHeader,DrawerHeaderTitle,DrawerBody,DrawerFooter,
  FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.changes=[]
function Example(){
  const [panel,setPanel]=React.useState('Start')
  const [open,setOpen]=React.useState(false)
  const close=()=>{window.changes.push(false);setOpen(false)}
  const entries=['Start','End','Bottom','Medium','Large','Full','Inline']
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{height:720,display:'flex'}}>
    <div style={{display:'flex',flex:1,minWidth:0,flexWrap:'wrap',gap:8,padding:16,alignContent:'start',alignItems:'start'}}>
      {entries.map(label=><Button key={label} onClick={()=>{window.changes.push(true);setPanel(label);setOpen(true)}}>{label}</Button>)}
    </div>
    <Drawer open={open} type={panel==='Inline'?'inline':'overlay'}
      position={panel==='Bottom'?'bottom':panel==='End'||panel==='Inline'?'end':'start'}
      size={['Medium','Large','Full'].includes(panel)?panel.toLowerCase():'small'}
      onOpenChange={(_,d)=>{if(!d.open)close()}}>
      <DrawerHeader><DrawerHeaderTitle action={<Button onClick={close}>Close</Button>}>Settings</DrawerHeaderTitle></DrawerHeader>
      <DrawerBody>Review your changes.</DrawerBody>
      <DrawerFooter><Button appearance="primary" onClick={close}>Apply</Button><Button onClick={close}>Cancel</Button></DrawerFooter>
    </Drawer>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<Example/>)
