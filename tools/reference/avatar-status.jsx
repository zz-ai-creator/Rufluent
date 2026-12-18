import React from 'react'
import {createRoot} from 'react-dom/client'
import {Avatar, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

const tile = {width:112,height:112,display:'flex',alignItems:'center',justifyContent:'center'}
function Status() {
  const [visible, setVisible] = React.useState(true)
  return <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}>
    <div style={{display:'flex'}}>
      <FluentProvider dir="rtl" style={{...tile,background:'#a8d7ef'}}>
        <Avatar name="Eli" size={72} active="active" badge={{status:'busy'}}/>
      </FluentProvider>
      <div style={{...tile,background:'#ffd8ab'}}>
        <Avatar name="Ada" size={72} image={{src:window.bands}} badge={visible?{status:'busy'}:undefined}/>
      </div>
    </div>
    <button onClick={()=>setVisible(!visible)}>Toggle status</button>
    <button>After</button>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<Status/>)
