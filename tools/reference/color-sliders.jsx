import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,ColorPicker,ColorSlider,AlphaSlider,ColorArea,Button} from '@fluentui/react-components'

function Example(){
  const [color,setColor]=React.useState({h:210,s:.6,v:.8,a:window.alpha ? 0.65 : 1})
  const [count,update]=React.useState(0)
  const change=(_,data)=>{
    update(n=>n+1)
    if(!window.locked)setColor(data.color)
  }
  const {h,s,v}=color
  const vertical=window.vertical
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{height:'100vh',boxSizing:'border-box',display:'flex',flexDirection:'column',alignItems:'flex-start',padding:24,gap:16}}>
    <Button>Before</Button>
    {window.standalone?<div className="standalone" style={{display:'flex',flexDirection:'column',width:300,gap:4}}>
      <ColorSlider defaultColor={{h:210,s:.6,v:.8,a:1}} aria-label="Hue" onChange={change}/>
      <ColorSlider channel="saturation" aria-label="Saturation" shape="square" onChange={change}/>
      <ColorSlider channel="value" aria-label="Value" onChange={change}/>
    </div>:<ColorPicker color={color} onColorChange={change} style={vertical?{height:300,flexDirection:"row",gap:16}:{width:300}}>
      {window.area?<ColorArea inputX={{'aria-label':'Saturation'}} inputY={{'aria-label':'Brightness'}}/>:<>
      <ColorSlider vertical={vertical} aria-label="Hue"/>
      {window.alpha?<AlphaSlider aria-label="Opacity"/>:<ColorSlider vertical={vertical} channel="saturation" aria-label="Saturation" shape="square"/>}
      {window.alpha?<AlphaSlider aria-label="Transparency" transparency shape="square"/>:<ColorSlider vertical={vertical} channel="value" aria-label="Value"/>}
      </>}
    </ColorPicker>}
    <Button>After</Button>
    <span id="status">HSV {Math.round(h)} {Math.round(s*100)} {Math.round(v*100)}{window.alpha?" "+Math.round(color.a*100):""} / {count}</span>
  </FluentProvider>
}
createRoot(document.querySelector('#app')).render(<Example/>)
