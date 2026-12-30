import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,TabListProvider,Tab,SwatchPickerProvider,ColorSwatch} from '@fluentui/react-components'
const noop=()=>{}
function Page(){
  const [dense,toggle]=React.useReducer(v=>!v,false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <Button onClick={toggle}>Change mode</Button>
      <div role="tablist" aria-label="Pages" id="tabs" style={{display:'flex',gap:8}}>
        <TabListProvider value={{appearance:'transparent',size:dense?'small':'medium',reserveSelectedTabSpace:true,selectedValue:dense?'notes':'home',onSelect:noop,getRegisteredTabs:()=>({registeredTabs:{}}),onRegister:noop,onUnregister:noop}}>
          <Tab value="home">Home</Tab><Tab value="notes">Notes</Tab>
        </TabListProvider>
      </div>
      <div role="radiogroup" aria-label="Colors" id="colors" style={{display:'flex',gap:8}}>
        <SwatchPickerProvider value={{isGrid:false,shape:dense?'square':'circular',size:dense?'small':'medium',selectedValue:dense?'red':'blue',requestSelectionChange:noop}}>
          <ColorSwatch aria-label="Red" value="red" color="#c4314b"/>
          <ColorSwatch aria-label="Mint" value="mint" color="#20b2aa" disabled/>
          <ColorSwatch aria-label="Blue" value="blue" color="#0f6cbd"/>
        </SwatchPickerProvider>
      </div>
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
