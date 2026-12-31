import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,TabList,Tab,Tag,InteractionTag,InteractionTagPrimary,
  InteractionTagSecondary,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const colors={
  colorCompoundBrandForeground1:'#a72d20',
  colorCompoundBrandForeground1Hover:'#005738',
  colorCompoundBrandForeground1Pressed:'#632279',
  colorCompoundBrandStroke:'#2a874a',
  colorCompoundBrandStrokeHover:'#7d1f69',
  colorCompoundBrandStrokePressed:'#98470d',
  colorBrandStroke1:'#e7540b',
  colorBrandBackground:'#782264',
  colorBrandBackgroundHover:'#0a5e54',
  colorBrandBackgroundPressed:'#4d2862',
  colorNeutralForegroundOnBrand:'#ffe3a6',
  colorNeutralStrokeOnBrand2:'#b1eeec',
  colorBrandBackground2:'#fff1ce',
  colorBrandBackground2Hover:'#f9d1c5',
  colorBrandBackground2Pressed:'#edd1fb',
  colorBrandForeground2:'#5d270d',
  colorBrandForeground2Hover:'#66091b',
  colorBrandForeground2Pressed:'#243f68',
  colorNeutralBackground3:'#e8d6f0',
  colorNeutralBackground3Hover:'#f1d7e1',
  colorNeutralBackground3Pressed:'#d4edce',
  colorSubtleBackgroundHover:'#f2ebbc',
  colorSubtleBackgroundPressed:'#c8dfef',
  colorNeutralStroke1Hover:'#7b2b4b',
  colorNeutralStroke1Pressed:'#59274e',
  colorNeutralForeground1:'#546828',
  colorNeutralForeground1Hover:'#953556',
  colorNeutralForeground1Pressed:'#6b2811',
  colorNeutralForeground2Hover:'#361d69',
  colorNeutralForeground2Pressed:'#451b29',
  colorNeutralForegroundDisabled:'#8b8498',
  colorNeutralBackgroundDisabled:'#ebe5e2',
  colorNeutralStrokeDisabled:'#b7b7ae',
}
const lists=[
  ['transparent','Files','Folders','Shared'],
  ['subtle','Monday','Tuesday','Friday'],
  ['subtle-circular','Red','Blue','Green'],
  ['filled-circular','Spring','Summer','Autumn'],
]
function Page(){
  const [custom,toggle]=React.useReducer(previous=>!previous,true)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...base,...colors}:base} style={{height:392,boxSizing:'border-box',
    display:'flex',flexDirection:'column',gap:16,padding:'16px 32px'}}>
    <button style={{width:112,height:32}} onClick={toggle}>Theme</button>
    {lists.map(([appearance,a,b,c])=>
      <TabList key={a} aria-label={appearance} appearance={appearance} selectedValue={a}>
        <Tab value={a} icon={<svg width="1em" height="1em" viewBox="0 0 20 20" aria-hidden="true">
          <path fill="currentColor" d="M4 4H16V16H4Z"/>
        </svg>}>{a}</Tab>
        <Tab value={b}>{b}</Tab>
        <Tab value={c} disabled>{c}</Tab>
      </TabList>)}
    <div style={{display:'flex',gap:16}}>
      <Tag>Index</Tag>
      <Tag appearance="brand">Topic</Tag>
      <InteractionTag appearance="brand"><InteractionTagPrimary>Browse</InteractionTagPrimary></InteractionTag>
      <InteractionTag selected>
        <InteractionTagPrimary hasSecondaryAction>Keep</InteractionTagPrimary>
        <InteractionTagSecondary aria-label="Remove"/>
      </InteractionTag>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
