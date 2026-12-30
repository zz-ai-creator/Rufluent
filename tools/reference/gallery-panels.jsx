import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webDarkTheme,webLightTheme,teamsHighContrastTheme,tokens,
  Button,SpinButton,Toaster,useToastController,Toast,ToastTitle,ToastBody,ToastFooter,ToastTrigger,
  Nav,NavSectionHeader,NavCategory,NavCategoryItem,NavSubItemGroup,NavSubItem,NavItem,NavDivider,
  NavDrawer,NavDrawerHeader,NavDrawerBody,NavDrawerFooter,DataGrid,DataGridHeader,DataGridBody,
  DataGridRow,DataGridHeaderCell,DataGridCell,createTableColumn,Dialog,DialogTrigger,DialogSurface,
  DialogBody,DialogTitle,DialogContent,DialogActions,TeachingPopover,TeachingPopoverTrigger,
  TeachingPopoverSurface,TeachingPopoverHeader,TeachingPopoverTitle,TeachingPopoverBody,
  TeachingPopoverCarousel,TeachingPopoverCarouselCard,TeachingPopoverCarouselFooter,
  TeachingPopoverCarouselNav,TeachingPopoverCarouselNavButton,TeachingPopoverCarouselPageCount
} from '@fluentui/react-components'

const rows=[['Design review','Product','March 12'],['Release','Development','March 18']]
const columns=['Milestone','Team','Due date'].map((label,i)=>createTableColumn({
  columnId:label, renderHeaderCell:()=>label, renderCell:r=>r[i]
}))
const indicator=label=>({checkboxIndicator:{'aria-label':label}})
function Deliveries(){
  return <DataGrid id="delivery" aria-label="Deliveries" items={rows} columns={columns}
    getRowId={r=>r[0]} selectionMode="multiselect" sortable>
    <DataGridHeader><DataGridRow selectionCell={indicator('All milestones')}>
      {({columnId,renderHeaderCell})=><DataGridHeaderCell sortable={columnId==='Team'}>{renderHeaderCell()}</DataGridHeaderCell>}
    </DataGridRow></DataGridHeader>
    <DataGridBody>{({item,rowId})=><DataGridRow key={rowId} selectionCell={indicator('Select '+item[0])}>
      {({renderCell})=><DataGridCell>{renderCell(item)}</DataGridCell>}
    </DataGridRow>}</DataGridBody>
  </DataGrid>
}
function Sheet(){
  const {dispatchToast}=useToastController('updates')
  React.useEffect(()=>{
    dispatchToast(
          <Toast id="calendar">
            <ToastTitle media={null} action={<ToastTrigger><Button size="small">Dismiss update</Button></ToastTrigger>}>Calendar updated</ToastTitle>
            <ToastBody>Team events synced.</ToastBody>
          </Toast>,{timeout:-1})
  },[])
  const col={display:'flex',flexDirection:'column',gap:24}
  const [contrast,setContrast]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <main style={{display:'grid',gridTemplateColumns:'546px 420px',gap:36,padding:24}}>
      <section style={col}>
        <nav id="projects" aria-label="Project pages">
          <Nav defaultSelectedValue="Overview">
            <NavSectionHeader>Workspace</NavSectionHeader>
            <NavItem value="Overview">Overview</NavItem>
            <NavCategory value="Documents">
              <NavCategoryItem>Documents</NavCategoryItem>
              <NavSubItemGroup>
                <NavSubItem value="Draft reports">Draft reports</NavSubItem>
                <NavSubItem value="Published reports">Published reports</NavSubItem>
              </NavSubItemGroup>
            </NavCategory>
            <NavDivider/>
            <NavItem value="Preferences">Preferences</NavItem>
          </Nav>
        </nav>
        <FluentProvider>
          <Deliveries/>
          <span>Selected milestones 1</span>
        </FluentProvider>
        <SpinButton id="hours" aria-label="Hours" value={0} min={0} max={8} step={.25}
          incrementButton={{'aria-label':'Increment value'}} decrementButton={{'aria-label':'Decrement value'}}/>
        <SpinButton id="limit" aria-label="Limit" defaultValue={8} readOnly
          incrementButton={{'aria-label':'Raise limit'}} decrementButton={{'aria-label':'Lower limit'}}/>
        <SpinButton id="pending" aria-label="Review team size" value={null} displayValue="Pending" min={3} max={7}
          incrementButton={{'aria-label':'Add reviewer'}} decrementButton={{'aria-label':'Remove reviewer'}}/>
        <FluentProvider theme={contrast?teamsHighContrastTheme:webLightTheme} style={{padding:16}}>
          <Button style={{marginLeft:.140625}} appearance="primary" id="contrast" onClick={()=>setContrast(true)}>Switch theme</Button>
        </FluentProvider>
        <Dialog>
          <DialogTrigger disableButtonEnhancement><Button id="open">Review changes</Button></DialogTrigger>
          <DialogSurface><DialogBody>
            <DialogTitle>Save changes?</DialogTitle>
            <DialogContent>The report has unsaved changes.</DialogContent>
            <DialogActions id="dialog">
              <DialogTrigger disableButtonEnhancement><Button>Cancel</Button></DialogTrigger>
              <DialogTrigger disableButtonEnhancement><Button appearance="primary">Confirm save</Button></DialogTrigger>
            </DialogActions>
          </DialogBody></DialogSurface>
        </Dialog>
      </section>
      <section style={col}>
        <div style={{height:194,background:tokens.colorNeutralBackground2,padding:8}}>
          <NavDrawer open type="inline" aria-label="Workspace folders" defaultSelectedValue="Inbox">
            <NavDrawerHeader>Folders</NavDrawerHeader>
            <NavDrawerBody id="folders">
              <NavItem value="Inbox">Project inbox</NavItem>
              <NavItem value="Archive" disabled>Archived files</NavItem>
              <NavItem value="Shared">Shared files</NavItem>
            </NavDrawerBody>
            <NavDrawerFooter><NavItem value="Storage">Storage usage</NavItem></NavDrawerFooter>
          </NavDrawer>
        </div>
        <div style={{...col,width:332,padding:16,background:tokens.colorNeutralBackground2}}>
          <div style={{width:292}}><Toast id="budget"><ToastTitle>Budget pinned</ToastTitle>
            <ToastBody subtitle="Current session">Find it in Finance.</ToastBody>
            <ToastFooter><Button size="small">Undo pin</Button></ToastFooter>
          </Toast></div>
          <div style={{position:'relative',height:100,width:332}}>
            <Toaster inline toasterId="updates"/>
          </div>
        </div>
        <div style={{...col,gap:16}}>
          <div style={{height:144,background:'#5c2e91',display:'grid',placeItems:'center',color:'white'}}>Decisions</div>
          <div style={{height:32}}/>
          <div style={{height:20}}/>
          <Guide/>
        </div>
      </section>
    </main>
  </FluentProvider>
}
function Guide(){
  const [,append]=React.useReducer((s,x)=>s+x,'')
  return <TeachingPopover
        onOpenChange={(_,d)=>append(d.open?'+':'-')}>
        <TeachingPopoverTrigger disableButtonEnhancement><Button id="guide">How to prepare</Button></TeachingPopoverTrigger>
        <TeachingPopoverSurface id="teaching" aria-label="Review guide">
          <TeachingPopoverHeader icon={<span aria-hidden="true">i</span>} dismissButton={{'aria-label':'Dismiss review guide'}}>Before the meeting</TeachingPopoverHeader>
          <TeachingPopoverCarousel defaultValue="invite" onValueChange={(_,d)=>append(d.value)}
            onFinish={(_,d)=>append('!'+d.value)}>
            {['invite','notes'].map((value,index)=><TeachingPopoverCarouselCard key={value} value={value}>
              <TeachingPopoverBody>
                <TeachingPopoverTitle>{['Invite a reviewer','Share the agenda'][index]}</TeachingPopoverTitle>
                {['Choose a teammate on the review page.','Send the draft and note any open questions.'][index]}
              </TeachingPopoverBody>
            </TeachingPopoverCarouselCard>)}
            <TeachingPopoverCarouselFooter previous={{children:'Back',altText:'Skip'}} next={{children:'Next step',altText:'Done'}}>
              <TeachingPopoverCarouselNav aria-label="Preparation steps">
                {value=><TeachingPopoverCarouselNavButton aria-label={value==='invite'?'Invitation step':'Agenda step'}/>}
              </TeachingPopoverCarouselNav>
              <TeachingPopoverCarouselPageCount>{(n,total)=>n+' of '+total}</TeachingPopoverCarouselPageCount>
            </TeachingPopoverCarouselFooter>
          </TeachingPopoverCarousel>
        </TeachingPopoverSurface>
      </TeachingPopover>
}
createRoot(document.getElementById('app')).render(<Sheet/>)
