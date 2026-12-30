"""Optical QMP diagnostic of the real packaged printer and keyboard KCMs.

The mouse is a positive control; keyboard navigation is measured separately
from persistence. Screenshots are retained unchanged. A negative result is
evidence for an upstream report, not a passing release qualification.
"""
import csv
import json
import io
import re
import subprocess
import time
from pathlib import Path
from PIL import Image, ImageChops


def run(out, qmp, press, click_label, close_native, native_text, wait_for, channel):
    wait_for("KEYBOARD_DIAGNOSTIC_READY",90)
    stream=channel.makefile("rwb",buffering=0)
    channel.settimeout(60)
    result={}
    def request(command):
        stream.write((command+"\n").encode())
        line=stream.readline(8192)
        assert line, command
        return json.loads(line)
    def shot(name):
        p=out/(name+".ppm")
        time.sleep(.7)
        qmp("screendump",filename=str(p.absolute()))
        return p
    def exact_make(name,label):
        # Make/model panes repeat manufacturer words. Only activate an entire
        # rendered row containing the manufacturer name, never a model prefix.
        for _ in range(20):
            frame=shot(name)
            raw=subprocess.check_output(["tesseract",str(frame),"stdout","--psm","11","tsv"],
                                       text=True,stderr=subprocess.DEVNULL)
            groups={}
            for word in csv.DictReader(io.StringIO(raw),delimiter="\t"):
                if word["text"].strip():
                    key=tuple(word[k] for k in ("page_num","block_num","par_num","line_num"))
                    groups.setdefault(key,[]).append(word)
            found=[row for row in groups.values()
                   if " ".join(x["text"] for x in row).casefold()==label.casefold()]
            if len(found)==1:
                row=found[0]
                x=(min(int(a["left"]) for a in row)+max(int(a["left"])+int(a["width"]) for a in row))/2
                y=(min(int(a["top"]) for a in row)+max(int(a["top"])+int(a["height"]) for a in row))/2
                with Image.open(frame) as im:w,h=im.size
                qmp("input-send-event",events=[{"type":"abs","data":{"axis":"x","value":int(x*32767/w)}},
                                               {"type":"abs","data":{"axis":"y","value":int(y*32767/h)}}])
                qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":True}}])
                time.sleep(.15)
                qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":False}}])
                return x,y
        raise RuntimeError("No unique native manufacturer row: "+label)
    def click(name, labels, timeout=10):
        if isinstance(labels,str):labels=(labels,)
        if len(labels)==1 and labels[0] in ("Brother","Canon"):
            return exact_make(name,labels[0])
        for label in labels:
            try:return click_label(out/(name+".ppm"),label,timeout=timeout,case_sensitive=False)
            except RuntimeError:pass
        raise RuntimeError("Missing actual rendered control: "+str(labels))
    def type_text(s):
        for c in s.lower():press("minus" if c=="-" else "spc" if c==" " else c)
    def title_top(frame,title):
        raw=subprocess.check_output(["tesseract",str(frame),"stdout","--psm","11","tsv"],
                                   text=True,stderr=subprocess.DEVNULL)
        groups={}
        for word in csv.DictReader(io.StringIO(raw),delimiter="\t"):
            if word["text"].strip():
                key=tuple(word[k] for k in ("page_num","block_num","par_num","line_num"))
                groups.setdefault(key,[]).append(word)
        norm=lambda s: re.sub(r"[^a-z]","",s.casefold())
        tops=[min(int(x["top"]) for x in row) for row in groups.values()
              if norm(" ".join(x["text"] for x in row))==norm(title)]
        assert tops, f"Native window title not readable: {title}"
        return min(tops)
    def maximize(name,title):
        before=shot(name+"-window-before")
        original=title_top(before,title)
        # An already maximized window may be restored at its last size by KWin.
        # Don't toggle it back. Require visible OS window geometry, not a
        # guessed control coordinate.
        if original>65:
            qmp("send-key",keys=[{"type":"qcode","data":"alt"},{"type":"qcode","data":"f10"}],**{"hold-time":60})
            for _ in range(8):
                after=shot(name+"-window-maximized")
                top=title_top(after,title)
                if top<65 and original-top>50:break
            else:raise RuntimeError(f"Native {title} did not maximize: {original} to {top}")
        else:
            after=shot(name+"-window-already-maximized")
            top=title_top(after,title)
            assert top<65
        print("QA_KEYBOARD_WINDOW_GEOMETRY",title,original,top,flush=True)
    def open_printer():
        request("printer")
        click("printer-queue","QAKeyboard",30)
        maximize("printer","Printers")
        try:click("printer-select",("Select…","Select...","Select"),5)
        except RuntimeError:
            # Put the pointer into the real scrollable page using an OCR
            # located label (the old pointer remained outside it).
            click("printer-scroll-anchor",("Queue Name:","Description:"),8)
            for _ in range(7):
                qmp("input-send-event",events=[{"type":"btn","data":{"button":"wheel-down","down":True}},{"type":"btn","data":{"button":"wheel-down","down":False}}])
            click("printer-select-scrolled",("Select…","Select...","Select"),10)
        for _ in range(20):
            s=native_text(out/"printer-dialog.ppm")
            if "printer" in s and "filter models" in s and "save" in s:break
            time.sleep(1)
        else:raise RuntimeError("Native Make/Model dialog not rendered: "+s)
    def open_locale():
        request("locale")
        s=native_text(out/"locale-open.ppm")
        for _ in range(30):
            if "filter languages" in s:break
            time.sleep(1)
            s=native_text(out/"locale-open.ppm")
        else:raise RuntimeError("Actual Plasma Keyboard locale KCM did not render")
        maximize("locale","On-Screen Keyboard")
    def save_printer():
        click("driver-save","Save")
        # Apply can legitimately be disabled after a broken keyboard selection.
        # Clicking it does not manufacture a selection; persistent CUPS state
        # is independently observed via the disposable queue.
        click("driver-apply","Apply")
        time.sleep(3)
    def apply_locale():
        click("locale-apply","Apply")
        time.sleep(2)
    def model_name(s):
        return " ".join(s["ppd"].values())
    def region_delta(before,after,anchor):
        # Optical delta around the actually clicked row; evidence of visual
        # change, not a claim that a new model actually persisted.
        with Image.open(before) as a,Image.open(after) as b:
            x,y=map(int,anchor); w,h=a.size
            box=(max(0,x-90),max(0,y-12),min(w,x+90),min(h,y+12))
            p=ImageChops.difference(a.convert("RGB").crop(box),b.convert("RGB").crop(box))
            count=sum(max(c)>20 for c in p.getdata())
            return count
    def pane_text(path):
        # The actual model pane sits in the right half of the centred dialog.
        # Ignore left-hand manufacturer list for this observation.
        import io
        with Image.open(path) as image:
            w,h=image.size
            crop=image.crop((w//2,0,w,h))
            buf=io.BytesIO();crop.save(buf,format="PNG")
        return subprocess.check_output(["tesseract","stdin","stdout","--psm","11"],
                                      input=buf.getvalue(),stderr=subprocess.DEVNULL).decode().lower()
    def filter_models():
        click("printer-filter","Filter Models")
        type_text("dcp-l25")
        press("ret")
        time.sleep(2)
    def return_to_list():
        request("stop")
        time.sleep(1)

    initial=request("state")
    assert "2500" in model_name(initial),initial
    try:
        # Make navigation: compare actual model-pane and selected row imagery;
        # escape to prove a highlight alone never mutates the queue.
        open_printer()
        anchor=click("make-brother","Brother")
        before=shot("make-mouse-baseline")
        press("down")
        after=shot("make-key-down")
        result["make"]={"row_delta":region_delta(before,after,anchor),
                            "before_model_pane":pane_text(before),
                            "after_key_model_pane":pane_text(after)}
        # Capture mouse control switching the real model pane.
        click("make-canon","Canon")
        mouse_make=shot("make-mouse-positive")
        result["make"]["after_mouse_model_pane"]=pane_text(mouse_make)
        assert pane_text(mouse_make)!=pane_text(before), "Mouse make choice did not change rendered list"
        # No Save: neither manufacturer highlight nor selection changes CUPS.
        press("esc")
        assert request("state")["ppd_sha256"]==initial["ppd_sha256"]
        return_to_list()

        # Model keyboard: real CUPS queue, same manufacturer and filtered
        # adjacent DCP-L25 models. A changed highlight is not enough.
        open_printer()
        click("model-brother","Brother")
        filter_models()
        anchor=click("model-first",("DCP-L2500D","DCP-L2500D series"))
        before=shot("model-before-arrow")
        press("down")
        after=shot("model-after-arrow")
        assert request("state")["ppd_sha256"]==initial["ppd_sha256"]
        save_printer()
        keyboard=request("state")
        result["model"]={"row_delta":region_delta(before,after,anchor),
                          "before":initial,"after_keyboard":keyboard,
                          "persisted_change":model_name(keyboard)!=model_name(initial),
                          "expected_next_model_persisted":"2510" in model_name(keyboard)}
        return_to_list()
        # Mouse control proves a different actual model can be saved/reopened.
        open_printer()
        click("model-brother-mouse","Brother")
        filter_models()
        click("model-second",("DCP-L2510D","DCP-L2510D series"))
        save_printer()
        mouse=request("state")
        assert "2510" in model_name(mouse),mouse
        assert mouse["ppd_sha256"]!=initial["ppd_sha256"]
        return_to_list()
        open_printer()
        shot("model-mouse-reopened")
        assert request("state")["ppd_sha256"]==mouse["ppd_sha256"]
        press("esc")
        return_to_list()
        result["model"]["mouse_persisted"]=mouse

        # Locale positive mouse control on actual KConfig. The initial fresh
        # account has no selected locale. A key test may highlight a row;
        # only Apply and persisted config establish actual settings change.
        open_locale()
        click("locale-filter",("Filter languages…","Filter languages...","Filter languages"))
        type_text("deutsch")
        click("locale-deutsch","Deutsch")
        apply_locale()
        locale_mouse=request("state")
        assert "de_DE" in locale_mouse["locales"],locale_mouse
        return_to_list()
        open_locale()
        shot("locale-mouse-reopened")
        assert request("state")["locales"]==locale_mouse["locales"]
        # Click the same actual German row twice, restoring its checked state
        # while placing native pointer focus. No click occurs on the next row.
        anchor=click("locale-focus","Deutsch")
        click("locale-focus-restore","Deutsch")
        before=shot("locale-before-arrow")
        press("down")
        moved=shot("locale-after-arrow")
        press("spc")
        shot("locale-after-space")
        # Settings must not be persisted before Apply.
        assert request("state")["locales"]==locale_mouse["locales"]
        apply_locale()
        locale_keyboard=request("state")
        result["locale"]={"row_delta":region_delta(before,moved,anchor),
                           "mouse":locale_mouse["locales"],
                           "after_keyboard":locale_keyboard["locales"],
                           "selected_other":("de_DE" in locale_keyboard["locales"]
                               and set(locale_keyboard["locales"].split(","))!=set(locale_mouse["locales"].split(",")))}
        return_to_list()
        open_locale()
        shot("locale-keyboard-reopened")
        assert request("state")["locales"]==locale_keyboard["locales"]
        return_to_list()
        request("done")
        wait_for("KEYBOARD_DIAGNOSTIC_DONE",30)
    finally:
        (out/"keyboard-observations.json").write_text(json.dumps(result,indent=2))
    print("QA_KEYBOARD_DIAGNOSTIC_RESULT",json.dumps(result),flush=True)
