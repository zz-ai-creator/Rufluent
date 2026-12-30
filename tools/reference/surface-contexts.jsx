import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,DialogProvider,DialogTitle,DrawerProvider,DrawerHeader,DrawerHeaderTitle,DrawerFooter} from '@fluentui/react-components'
function Page(){
  const [index,next]=React.useReducer(v=>(v+1)%4,0)
  const scrollState=['none','top','middle','bottom'][index]
  const id='draft-'+index
  const heading='sharing-'+index
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <Button onClick={next}>Change position</Button>
      <div id="notice" role="group" aria-labelledby={id} style={{width:340}}>
        <DialogProvider value={{dialogTitleId:id,modalType:'modal'}}>
          <DialogTitle>Design review</DialogTitle>
        </DialogProvider>
      </div>
      <div id="commands" role="group" aria-labelledby={heading} style={{width:340,display:'flex',flexDirection:'column'}}>
        <DialogProvider value={{dialogTitleId:heading,modalType:'modal'}}>
          <DrawerProvider value={{scrollState,setScrollState:()=>{}}}>
            <DrawerHeader><DrawerHeaderTitle>Sharing</DrawerHeaderTitle></DrawerHeader>
            <div style={{padding:24}}>Position {scrollState}</div>
            <DrawerFooter><Button>Details</Button></DrawerFooter>
          </DrawerProvider>
        </DialogProvider>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
