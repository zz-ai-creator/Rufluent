import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,MenuProvider,MenuListProvider,MenuTriggerContextProvider,MenuItem} from '@fluentui/react-components'
function Page(){
  const [compact,toggle]=React.useReducer(x=>!x,false)
  const [history,record]=React.useState('')
  const context={persistOnItemClick:compact,setOpen:(_,d)=>{if(!d.open)record(h=>h+'C')}}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div id="host" style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <Button onClick={toggle}>Toggle commands</Button>
      <MenuProvider value={context}>
        <div role="menu" aria-label="Actions" style={{display:'flex',flexDirection:'column',width:240}}>
          <MenuListProvider value={{hasCheckmarks:!compact,hasIcons:!compact,setFocusByFirstCharacter:()=>{}}}>
            <MenuItem>Rename</MenuItem>
            <MenuTriggerContextProvider value={true}>
              <MenuItem>Export</MenuItem>
            </MenuTriggerContextProvider>
            <MenuItem disabled>Archive</MenuItem>
          </MenuListProvider>
        </div>
      </MenuProvider>
      <Button>{'History '+history+'.'}</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
