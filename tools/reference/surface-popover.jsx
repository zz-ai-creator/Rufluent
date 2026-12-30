import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,PopoverProvider,PopoverTrigger,PopoverSurface} from '@fluentui/react-components'
function Page(){
  const [open,toggle]=React.useReducer(x=>!x,false)
  const triggerRef=React.useRef(null)
  const contentRef=React.useRef(null)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div id="host" style={{padding:36,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:28}}>
      <PopoverProvider value={{open,toggleOpen:toggle,triggerRef,contentRef,inline:true,size:'small',appearance:'brand'}}>
        <PopoverTrigger disableButtonEnhancement><Button>View details</Button></PopoverTrigger>
        {open&&<PopoverSurface aria-label="Update">Ready to share</PopoverSurface>}
      </PopoverProvider>
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
