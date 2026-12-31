import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, webLightTheme, webDarkTheme, DrawerProvider, DrawerHeader,
  DrawerHeaderNavigation, DrawerHeaderTitle, DrawerBody, DrawerFooter} from '@fluentui/react-components'

const custom = {
  spacingHorizontalXXL:'30px', spacingHorizontalL:'12px', spacingHorizontalS:'14px',
  spacingVerticalXXL:'18px', spacingVerticalL:'22px', spacingVerticalS:'6px',
  fontSizeBase500:'22px', lineHeightBase500:'32px', fontWeightSemibold:700,
}
const panel={display:'flex', flexDirection:'column', height:240}
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
    style={{...panel,height:'100vh',padding:12,gap:12,boxSizing:'border-box'}}>
    <div style={panel}>
      <DrawerProvider value={{scrollState:'middle',setScrollState:()=>{}}}>
        <DrawerHeader>
          <DrawerHeaderNavigation aria-label="History"><div>Back</div></DrawerHeaderNavigation>
          <DrawerHeaderTitle action={<div>Close</div>}>Report</DrawerHeaderTitle>
        </DrawerHeader>
        <DrawerBody><div>Content</div></DrawerBody>
        <DrawerFooter><div>Save</div><div>Cancel</div></DrawerFooter>
      </DrawerProvider>
    </div>
    <div style={{...panel,height:108}}>
      <DrawerBody><div style={{height:'100%',backgroundColor:'var(--colorNeutralBackground3)'}}>Standalone</div></DrawerBody>
    </div>
    <button style={{width:96,height:32}} onClick={next}>Next</button>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
