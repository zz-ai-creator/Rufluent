import React from 'react'
import {createRoot} from 'react-dom/client'
import {AlphaSlider,ColorArea,ColorSlider,FluentProvider,Image,InteractionTag,
  InteractionTagPrimary,InteractionTagSecondary,Tag,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors={colorNeutralStroke1:'#c81483',colorNeutralForeground4:'#16835f',
  colorNeutralStrokeDisabled:'#ab6720',colorBrandStroke2:'#006ac8'}

function Pair({title,...props}){
  return <InteractionTag {...props}>
    <InteractionTagPrimary hasSecondaryAction>{title}</InteractionTagPrimary>
    <InteractionTagSecondary aria-label={'Remove '+title.toLowerCase()}/>
  </InteractionTag>
}
function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,true)
  const base=window.dark?webDarkTheme:webLightTheme
  const theme=custom?{...base,...colors}:base
  return <FluentProvider theme={theme} style={{position:'relative',height:480}}>
    <button style={{position:'absolute',left:32,top:16,width:112,height:32}} onClick={toggle}>Theme</button>
    <div style={{position:'absolute',left:32,top:80,width:300,display:'flex',flexDirection:'column',gap:8}}>
      <ColorArea inputX={{'aria-label':'Saturation'}} inputY={{'aria-label':'Brightness'}}/>
      <AlphaSlider aria-label="Opacity"/>
      <ColorSlider aria-label="Hue"/>
    </div>
    <div style={{position:'absolute',left:400,top:48,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Image src={window.tile} alt="Tile" width={48} height={40} bordered/>
      <Tag appearance="outline">Paper</Tag>
      <Tag appearance="outline" disabled>Locked</Tag>
      <Pair title="Open"/>
      <Pair title="Print" appearance="outline"/>
      <Pair title="Plan" appearance="brand"/>
      <Pair title="Read" appearance="outline" disabled/>
    </div>
    <FluentProvider dir="rtl" theme={theme} style={{position:'absolute',left:400,top:392,width:240,display:'flex'}}>
      <div><Pair title="Save"/></div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
