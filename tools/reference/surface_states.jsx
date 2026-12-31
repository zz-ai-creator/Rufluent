import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Card,Tree,TreeItem,TreeItemLayout,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors={
  colorNeutralBackground1Selected:'#ffe0d1',
  colorNeutralBackground2Selected:'#cee5ff',
  colorTransparentBackgroundSelected:'#f3edcb',
  colorSubtleBackgroundSelected:'#d4f0da',
  colorNeutralStroke1Selected:'#713356',
  colorNeutralStroke1Hover:'#6d4c9a',
  colorNeutralStroke1Pressed:'#385c1a',
  colorTransparentBackgroundHover:'#f4decb',
  colorTransparentBackgroundPressed:'#f0bedd',
  colorSubtleBackgroundHover:'#d5bfd9',
  colorSubtleBackgroundPressed:'#d6e39f',
  colorNeutralForeground1Selected:'#65302d',
  colorNeutralForeground2Selected:'#19495e',
}
function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,true)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...base,...colors}:base} style={{height:440,boxSizing:'border-box',
    display:'flex',flexDirection:'column',gap:16,padding:'16px 32px'}}>
    <button style={{width:112,height:32}} onClick={toggle}>Theme</button>
    <Card aria-label="Filled" appearance="filled" defaultSelected={true}><div style={{height:20}}>Filled</div></Card>
    <Card aria-label="Alternative" appearance="filled-alternative" defaultSelected={true}><div style={{height:20}}>Alternative</div></Card>
    <Card aria-label="Outline" appearance="outline" defaultSelected={true}><div style={{height:20}}>Outline</div></Card>
    <Card aria-label="Subtle" appearance="subtle" defaultSelected={true}><div style={{height:20}}>Subtle</div></Card>
    <Card aria-label="Clear" appearance="outline" defaultSelected={false}><div style={{height:20}}>Clear</div></Card>
    <Tree aria-label="Workspace">
      <TreeItem itemType="leaf" value="archive"><TreeItemLayout>Archive</TreeItemLayout></TreeItem>
    </Tree>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
