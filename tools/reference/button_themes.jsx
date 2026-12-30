import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, ToggleButton, FluentProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const standard = window.dark ? webDarkTheme : webLightTheme
const palette = {
  ...standard,
  colorNeutralForeground1Hover: '#6e2347',
  colorNeutralForeground1Pressed: '#68135b',
  colorNeutralForeground1Selected: '#45234a',
  colorNeutralBackground1Selected: '#f7ccf2',
  colorBrandBackgroundSelected: '#792db0',
  colorNeutralForeground2: '#bb578b',
  colorNeutralForeground2Selected: '#550044',
  colorNeutralForeground2Hover: '#081673',
  colorNeutralForeground2Pressed: '#5b0768',
  colorNeutralForeground2BrandSelected: '#a53102',
  colorNeutralForeground2BrandHover: '#156023',
  colorNeutralForeground2BrandPressed: '#624f07',
  colorSubtleBackground: '#fee0a5',
  colorSubtleBackgroundSelected: '#e0fab3',
  colorSubtleBackgroundHover: '#79efaa',
  colorSubtleBackgroundPressed: '#dec1f1',
  colorTransparentBackground: '#b3e3fc',
  colorTransparentBackgroundSelected: '#fec1ce',
  colorTransparentBackgroundHover: '#c9c0fe',
  colorTransparentBackgroundPressed: '#e6f4c1'
}
const glyph = <svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true"><path fill="currentColor" d="M4 4H16V16H4Z"/></svg>
const appearances = ['secondary', 'primary', 'outline', 'subtle', 'transparent']
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={palette}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,height:152,boxSizing:'border-box'}}>
    {['Plain','On','Off'].map((label,row)=>{
      const Control = row===1 ? ToggleButton : Button
      return <div key={label} style={{display:'flex',gap:12}}>
        {appearances.map((appearance,i)=>
          <Control appearance={appearance} icon={glyph} key={appearance}
            {...(row===1?{checked:true}:{disabled:row===2})}>{label}{i}</Control>)}
      </div>
    })}
  </FluentProvider>)
