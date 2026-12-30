import React from 'react'
import {FluentProvider,Button,teamsHighContrastTheme,teamsLightTheme,tokens} from '@fluentui/react-components'

// Same outer widths and spacing as apps/gallery/src/App.rv. Independent
// examples are packed vertically, without changing the horizontal flow.
export function Gallery({children}){
  return <div style={{display:'flex',width:880,background:tokens.colorNeutralBackground2}}>
    <div aria-hidden="true" style={{width:220,flexShrink:0,background:tokens.colorNeutralBackground1}}/>
    <main style={{display:'flex',flexDirection:'column',flexGrow:1,minWidth:0,padding:32,gap:16}}>
      {children}
    </main>
  </div>
}

export function Section({children}){
  return <div style={{display:'flex',flexDirection:'column',gap:16,padding:24,borderRadius:8,
    border:'1px solid '+tokens.colorNeutralStroke2,background:tokens.colorNeutralBackground1}}>
    {children}
  </div>
}

export function ThemePreview({contrast=false,...button}){
  return <FluentProvider theme={contrast?teamsHighContrastTheme:teamsLightTheme}>
    <div data-row="" style={{display:'flex',alignItems:'center',gap:16,padding:16}}>
      <span>{contrast?'High contrast preview':'Teams preview'}</span>
      <Button appearance="primary" {...button}>Switch theme</Button>
    </div>
  </FluentProvider>
}
