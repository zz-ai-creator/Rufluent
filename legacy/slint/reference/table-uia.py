from pathlib import Path
import sys,time,json,ctypes,tempfile
from ctypes import wintypes
user32=ctypes.WinDLL("user32")
user32.SetThreadDpiAwarenessContext.restype=wintypes.HANDLE
assert user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
d=Path(__file__).resolve().parents[1]/'.local/table-uia'
sys.path.insert(0,str(d.parent/'announce/python'))
import comtypes.client as client
from comtypes import COMError
uia=client.GetModule('UIAutomationCore.dll')
api=client.CreateObject(uia.CUIAutomation,interface=uia.IUIAutomation)
import os,subprocess
user32.GetForegroundWindow.restype=wintypes.HWND
user32.GetWindowLongW.argtypes=(wintypes.HWND,ctypes.c_int)
def find(pid):
    found=[]
    @ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def visit(h,_):
        p=wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(h),ctypes.byref(p))
        if p.value==pid and user32.IsWindowVisible(wintypes.HWND(h)):
            title=ctypes.create_unicode_buffer(100)
            user32.GetWindowTextW(wintypes.HWND(h),title,100)
            if title.value.startswith('Table/'):found.append((h,*title.value.split('/')[1:]))
        return True
    user32.EnumWindows(visit,0)
    if not found:return (None,)
    return found[0]
def read(h,pid):
    assert user32.GetWindowLongW(h,-20)&0x08000008==0x08000000
    assert user32.GetForegroundWindow()!=h
    window=api.ElementFromHandle(h)
    assert window.CurrentProcessId==pid
    nodes=window.FindAll(uia.TreeScope_Descendants,api.CreateTrueCondition())
    controls=[nodes.GetElement(i) for i in range(nodes.Length)]
    return controls

def pattern(el,name):
    raw=el.GetCurrentPattern(getattr(uia,'UIA_'+name+'PatternId'))
    return raw.QueryInterface(getattr(uia,'IUIAutomation'+name+'Pattern')) if raw else None

assert os.environ['RUFLUENT_BACKGROUND_TEST']=='1'
from contextlib import contextmanager

@contextmanager
def fixture(*args):
    app=subprocess.Popen([d.parent/'text-cargo/debug/table-uia.exe',*args],creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(60):
            time.sleep(.1)
            h=find(app.pid)[0]
            if h:break
        assert h
        read(h,app.pid)
        time.sleep(.6)
        yield app,h
    finally:
        if app.poll() is None:app.terminate()
        app.wait(timeout=5)

def children(parent,role):
    nodes=parent.FindAll(uia.TreeScope_Children,api.CreateTrueCondition())
    return [e for e in (nodes.GetElement(i) for i in range(nodes.Length)) if e.CurrentAriaRole==role]

def expect_grid_error(grid,row,col,hresult):
    try:
        grid.GetItem(row,col)
    except COMError as exc:
        assert exc.hresult==hresult,(row,col,exc.hresult)
    else:
        raise AssertionError(("Unexpected cell",row,col))

def headers_of(array):
    return [array.GetElement(i).CurrentName for i in range(array.Length)]

def grid_contract(owner,rows,columns,headers):
    grid=pattern(owner,"Grid")
    table=pattern(owner,"Table")
    assert (grid.CurrentRowCount,grid.CurrentColumnCount)==(rows,columns)
    assert table.CurrentRowOrColumnMajor==0
    assert headers_of(table.GetCurrentColumnHeaders())==headers
    assert table.GetCurrentRowHeaders().Length==0
    for i,j in [(-1,0),(rows,0),(0,-1),(0,columns)]:
        expect_grid_error(grid,i,j,-2147024809)  # E_INVALIDARG
    return grid

def check_item(owner,grid,row,col,expected,headers):
    cell=grid.GetItem(row,col)
    assert api.CompareElements(cell,expected),(row,col,cell.CurrentName,expected.CurrentName)
    item=pattern(cell,"GridItem")
    assert (item.CurrentRow,item.CurrentColumn,item.CurrentRowSpan,item.CurrentColumnSpan)==(row,col,1,1)
    assert api.CompareElements(item.CurrentContainingGrid,owner)
    info=pattern(cell,"TableItem")
    assert headers_of(info.GetCurrentColumnHeaderItems())==headers
    assert info.GetCurrentRowHeaderItems().Length==0

def snapshot(app,h,case):
    grid=case["grid"]
    table_role="grid" if grid else "table"
    cell_role="gridcell" if grid else "cell"
    tables=[e for e in read(h,app.pid) if e.CurrentAriaRole==table_role]
    names={r:[] for r in (table_role,"row","columnheader",cell_role,"button")}
    sorts=[]
    buttons=[]
    for table in tables:
        assert table.CurrentControlType==(uia.UIA_DataGridControlTypeId if grid else uia.UIA_TableControlTypeId)
        names[table_role].append(table.CurrentName)
        rows=children(table,"row")
        assert len(rows)==4,len(rows)
        titles=["File","Owner","Status"]
        coords=grid_contract(table,4,3,titles)
        for i,row in enumerate(rows):
            names["row"].append(row.CurrentName or "")
            kind=cell_role if i else "columnheader"
            cells=children(row,kind)
            assert len(cells)==3,(kind,len(cells))
            xs=[e.CurrentBoundingRectangle.left for e in cells]
            assert len(set(xs))==3 and xs==sorted(xs,reverse=case["rtl"]),xs
            for j,cell in enumerate(cells):
                check_item(table,coords,i,j,cell,[titles[j]])
                assert not cell.CurrentAutomationId
                names[kind].append(cell.CurrentName)
                if not i:
                    sort=next((a[5:] for a in cell.CurrentAriaProperties.split(";") if a.startswith("sort=")),"none")
                    sorts.append(sort)
                    actions=children(cell,"button")
                    assert len(actions)==1
                    names["button"].append(actions[0].CurrentName)
                    buttons.append(actions[0])
    return names,sorts,buttons

tests=json.loads((d/"tests.json").read_text(encoding="utf8"))
assert len(tests)==6
for case in tests:
    with fixture("grid" if case["grid"] else "flex" if case["flex"] else "html","rtl" if case["rtl"] else "ltr") as (app,h):
        for step in case["steps"]:
            index=step["index"]
            if index>=0:
                pattern(buttons[index],"Invoke").Invoke()
                time.sleep(.15)
            names,sorts,buttons=snapshot(app,h,case)
            for role,actual in names.items():
                expected=[label for kind,label in step["ax"] if kind==role]
                assert actual==expected,(role,index,actual,expected)
            assert sorts==step["sort"],(index,sorts,step["sort"])
        print("grid",case["grid"],"flex",case["flex"],"rtl",case["rtl"],len(case["steps"]),"UIA states passed")


def check_selection(app,h,case,step):
    grid=case["grid"]
    tables=[e for e in read(h,app.pid) if e.CurrentAriaRole==("grid" if grid else "table")]
    assert len(tables)==len(step["tables"])==(1 if grid else 6)
    controls=[]
    for table,expected in zip(tables,step["tables"]):
        assert table.CurrentName==expected["name"],(table.CurrentName,expected["name"])
        rows=children(table,"row")
        assert len(rows)==len(expected["rows"])==4
        coords=grid_contract(table,4,4 if grid else 2,["File","Owner","Status"] if grid else ["File"])
        for i,(row,ref) in enumerate(zip(rows,expected["rows"])):
            assert (row.CurrentName or "")==ref["name"],(row.CurrentName,ref)
            cells=children(row,"gridcell" if grid else "cell")
            assert len(cells)==(1 if not i else 4 if grid else 2)
            first=cells[0]
            check_item(table,coords,i,0,first,[])
            if i:
                check_item(table,coords,i,1,cells[1],["File"])
            assert (first.CurrentName or "")==ref["cell"],(first.CurrentName,ref)
            if "cellSelected" in ref:
                sel=pattern(first,"SelectionItem")
                assert sel and bool(sel.CurrentIsSelected)==ref["cellSelected"],ref
            buttons=children(first,"checkbox")+children(first,"radio")
            assert len(buttons)==int("control" in ref),ref
            if not buttons:continue
            button=buttons[0]
            role,label,checked=ref["control"]
            assert button.CurrentAriaRole==role and (button.CurrentName or "")==label,ref
            if role=="checkbox":
                action=pattern(button,"Toggle")
                actual=["false","true","mixed"][action.CurrentToggleState]
                controls.append(action.Toggle)
            else:
                action=pattern(button,"SelectionItem")
                actual="true" if action.CurrentIsSelected else "false"
                controls.append(action.Select)
            assert checked==actual,(step["target"],ref,actual)
            if grid and i:
                item=pattern(row,"SelectionItem")
                assert api.CompareElements(item.CurrentSelectionContainer,table)
                assert bool(item.CurrentIsSelected)==ref["selected"]
                assert ref["selected"]==(actual=="true"),ref
    return controls

selection=json.loads((d/"selection.json").read_text(encoding="utf8"))
assert len(selection)==8
assert sum(len(c["steps"]) for c in selection)==62
for case in selection:
    with fixture("selection","grid" if case["grid"] else "table","single" if case["single"] else "multiple",
                 "flex" if case["flex"] else "html","rtl" if case["rtl"] else "ltr") as (app,h):
        for step in case["steps"]:
            if step["target"] is not None:
                controls[step["target"]]()
                time.sleep(.12)
            controls=check_selection(app,h,case,step)
        print("selection",case["grid"],case["single"],case["flex"],case["rtl"],len(case["steps"]),"states passed")

for direction in ("ltr","rtl"):
    for mode in ("single","multiple"):
        with fixture("selection","grid",mode,"html",direction) as (app,h):
            grid=next(e for e in read(h,app.pid) if e.CurrentAriaRole=="grid")
            selection_pattern=pattern(grid,"Selection")
            assert bool(selection_pattern.CurrentCanSelectMultiple)==(mode=="multiple")
            actions=[(1,"Select",[1]),(1,"Select",[1]),(2,"Select",[2])]
            if mode=="multiple":
                actions.extend([(1,"AddToSelection",[1,2]),(1,"Select",[1]),
                                (2,"AddToSelection",[1,2]),(1,"RemoveFromSelection",[2]),
                                (2,"RemoveFromSelection",[])])
            actions.append((3,"Select",[3]))
            for i,verb,expected in actions:
                rows=children(grid,"row")
                target=children(rows[i],"gridcell")[0] if i==3 else rows[i]
                getattr(pattern(target,"SelectionItem"),verb)()
                time.sleep(.15)
                items=selection_pattern.GetCurrentSelection()
                assert (items.Length if items else 0)==len(expected),expected
                for j,index in enumerate(expected):
                    assert api.CompareElements(items.GetElement(j),rows[index]),(verb,index)
            print("direct selection",direction,mode,len(actions),"actions passed")

# A 367 px page shows nine whole or partial 45 px rows. UIA positions include the header.
def virtual_snapshot(app,h,first,last_selected,cursor):
    nodes=read(h,app.pid)
    grid,=[e for e in nodes if e.CurrentAriaRole=="grid"]
    assert grid.CurrentName=="Files"
    rows=children(grid,"row")
    selected_rows=pattern(grid,"Selection").GetCurrentSelection()
    assert selected_rows.Length==int(bool(last_selected))
    offscreen=[r for r in rows if r.CurrentIsOffscreen]
    if last_selected:
        index=int(last_selected.split("-")[1])
        selected_row=selected_rows.GetElement(0)
        assert selected_row.GetCurrentPropertyValue(uia.UIA_PositionInSetPropertyId)==index+1
        assert bool(selected_row.CurrentIsOffscreen)==(not first < index <= first+9)
        assert pattern(selected_row,"SelectionItem").CurrentIsSelected
        assert sum(bool(api.CompareElements(selected_row,r)) for r in rows)==1
        if selected_row.CurrentIsOffscreen:
            assert selected_row.CurrentName==f"File {index}"
    assert len(offscreen)==int(bool(last_selected) and bool(selected_row.CurrentIsOffscreen))
    rows=[r for r in rows if not r.CurrentIsOffscreen]
    coords=grid_contract(grid,25,4,["File","Owner","Status"])
    for index in range(1,25):
        if not first < index <= first+9:
            expect_grid_error(coords,index,1,-2147220991)  # UIA_E_ELEMENTNOTAVAILABLE
    positions=[r.GetCurrentPropertyValue(uia.UIA_PositionInSetPropertyId) for r in rows]
    assert positions==[1]+list(range(first+2,first+11)),positions
    assert all(r.GetCurrentPropertyValue(uia.UIA_SizeOfSetPropertyId)==25 for r in rows)
    _,kind,start,count,current,selected=find(app.pid)
    assert kind=="Virtual" and int(start)==first and 9<=int(count)<=14
    assert int(current)==cursor and selected==last_selected,(current,selected)
    radios=[]
    for i,row in enumerate(rows[1:],first+1):
        cells=children(row,"gridcell")
        assert len(cells)==4 and cells[1].CurrentName==f"File {i}"
        check_item(grid,coords,i,1,cells[1],["File"])
        radio,=children(cells[0],"radio")
        action=pattern(radio,"SelectionItem")
        assert bool(action.CurrentIsSelected)==(last_selected==f"file-{i}")
        radios.append(action)
    return radios

for direction in ("ltr","rtl"):
    with tempfile.TemporaryDirectory(dir=d) as folder:
        request=Path(folder)/"command"
        def dispatch(key):
            temp=request.with_suffix(".tmp")
            temp.write_text(key,encoding="ascii")
            temp.replace(request)
            for _ in range(100):
                if not request.exists():break
                time.sleep(.02)
            assert not request.exists(),key
            time.sleep(.18)
        with fixture("virtual",str(request),direction) as (app,h):
            virtual_snapshot(app,h,0,"",-1)
            dispatch("middle")
            virtual_snapshot(app,h,11,"",-1)[0].Select()
            time.sleep(.2)
            virtual_snapshot(app,h,11,"file-12",12)
            dispatch("end")
            virtual_snapshot(app,h,15,"file-12",24)[-1].Select()
            time.sleep(.2)
            virtual_snapshot(app,h,15,"file-24",24)
            dispatch("home")
            virtual_snapshot(app,h,15,"file-24",0)
            dispatch("down")
            virtual_snapshot(app,h,0,"file-24",1)
            dispatch("end")
            virtual_snapshot(app,h,15,"file-24",24)
            print("Virtual grid",direction,"8 UIA states passed")

        with fixture("virtual",str(request),direction,"multiple") as (app,h):
            grid=next(e for e in read(h,app.pid) if e.CurrentAriaRole=="grid")
            pattern(children(grid,"row")[1],"SelectionItem").Select()
            time.sleep(.2)
            dispatch("end")
            selection=pattern(grid,"Selection")
            items=selection.GetCurrentSelection()
            assert items.Length==1 and items.GetElement(0).CurrentIsOffscreen
            item=pattern(items.GetElement(0),"SelectionItem")
            assert api.CompareElements(item.CurrentSelectionContainer,grid)
            visible=children(grid,"row")[1]
            pattern(visible,"SelectionItem").AddToSelection()
            time.sleep(.2)
            both=selection.GetCurrentSelection()
            assert sorted(both.GetElement(i).GetCurrentPropertyValue(uia.UIA_PositionInSetPropertyId)
                          for i in range(both.Length))==[2,17]
            item.RemoveFromSelection()
            time.sleep(.2)
            remaining=selection.GetCurrentSelection()
            assert remaining.Length==1 and api.CompareElements(remaining.GetElement(0),visible)
            pattern(visible,"SelectionItem").RemoveFromSelection()
            time.sleep(.2)
            assert selection.GetCurrentSelection().Length==0
            dispatch("start")
            assert not pattern(children(grid,"row")[1],"SelectionItem").CurrentIsSelected
            assert grid.CurrentClassName=="RVirtualDataGrid" and not pattern(grid,"Value")
            rows=children(grid,"row")
            pattern(rows[1],"SelectionItem").AddToSelection()
            time.sleep(.2)
            for _ in range(2):
                pattern(children(rows[3],"gridcell")[0],"SelectionItem").Select()
                time.sleep(.2)
                only=selection.GetCurrentSelection()
                assert only.Length==1 and api.CompareElements(only.GetElement(0),rows[3])
            print("Virtual grid",direction,"offscreen removal and exclusive selection passed")


# Windows x64 PROCESS_MEMORY_COUNTERS_EX packs cb and PageFaultCount into the first word.
def usage(app):
    assert ctypes.sizeof(ctypes.c_size_t)==8
    counters=(ctypes.c_size_t*10)()
    size=ctypes.sizeof(counters)
    counters[0]=size
    assert ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(app._handle),ctypes.byref(counters),size)
    return [round(counters[k]/1048576,2) for k in (2,9)]
with tempfile.TemporaryDirectory(dir=d) as folder:
    for size in (100,1000,5000):
        with fixture("virtual",str(Path(folder)/"command"),"ltr","multiple",f"rows={size}") as (app,h):
            grid=next(e for e in read(h,app.pid) if e.CurrentAriaRole=="grid")
            header=children(grid,"row")[0]
            toggle=pattern(children(children(header,"gridcell")[0],"checkbox")[0],"Toggle")
            sel=pattern(grid,"Selection")
            stats=[usage(app)]
            for count in (size,0,size,0):
                start=time.monotonic()
                toggle.Toggle()
                for _ in range(100):
                    time.sleep(.025)
                    items=sel.GetCurrentSelection()
                    if items.Length==count:break
                assert items.Length==count,(items.Length,count)
                stats.append([round((time.monotonic()-start)*1000),*usage(app)])
            print("selection rows, baseline [WS MiB, private MiB], select/clear x2 [ms, WS MiB, private MiB]",size,stats,flush=True)
            toggle.Toggle()
            for _ in range(100):
                time.sleep(.025)
                items=sel.GetCurrentSelection()
                if items.Length==size:break
            assert items.Length==size
            target=items.GetElement(size-1)
            assert target.CurrentIsOffscreen
            before=target.GetCurrentPropertyValue(uia.UIA_PositionInSetPropertyId)
            start=time.monotonic()
            pattern(target,"SelectionItem").Select()
            for _ in range(100):
                time.sleep(.025)
                items=sel.GetCurrentSelection()
                if items.Length==1:break
            assert items.Length==1,items.Length
            assert items.GetElement(0).GetCurrentPropertyValue(uia.UIA_PositionInSetPropertyId)==before==size+1
            elapsed=round((time.monotonic()-start)*1000)
            print("exclusive offscreen",size,elapsed,"ms")
            (d/f"selection-memory-{size}.json").write_text(json.dumps(dict(rows=size,baseline=stats[0],samples=stats[1:],exclusive_ms=elapsed)),encoding="utf8")
