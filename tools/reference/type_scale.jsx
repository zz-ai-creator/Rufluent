import React from 'react'
import {createRoot} from 'react-dom/client'
import * as Fluent from '@fluentui/react-components'

const names=Object.keys(Fluent.typographyStyles).map(key=>key[0].toUpperCase()+key.slice(1))
const tokens={
  "fontFamilyBase": "Arial",
  "fontWeightRegular": 700,
  "fontWeightSemibold": 400,
  "fontWeightBold": 600,
  "fontSizeBase100": "11px",
  "lineHeightBase100": "16px",
  "fontSizeBase200": "13px",
  "lineHeightBase200": "18px",
  "fontSizeBase300": "15px",
  "lineHeightBase300": "22px",
  "fontSizeBase400": "17px",
  "lineHeightBase400": "24px",
  "fontSizeBase500": "19px",
  "lineHeightBase500": "26px",
  "fontSizeBase600": "22px",
  "lineHeightBase600": "30px",
  "fontSizeHero700": "26px",
  "lineHeightHero700": "32px",
  "fontSizeHero800": "30px",
  "lineHeightHero800": "38px",
  "fontSizeHero900": "36px",
  "lineHeightHero900": "48px",
  "fontSizeHero1000": "56px",
  "lineHeightHero1000": "76px"
}
function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,false)
  const base=window.dark?Fluent.webDarkTheme:Fluent.webLightTheme
  return <Fluent.FluentProvider theme={custom?{...base,...tokens}:base}
    style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:6,padding:16,boxSizing:'border-box',height:'100vh'}}>
    {names.map(name=>React.createElement(Fluent[name],{key:name,id:name},name))}
    <Fluent.Text id="Text">Text</Fluent.Text>
    <button style={{width:96,height:32}} onClick={toggle}>Theme</button>
  </Fluent.FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
