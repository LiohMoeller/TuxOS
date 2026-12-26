"""Read exact text from the real Plasma account carousel, preserving evidence."""
import csv
import io
import subprocess
from PIL import Image, ImageOps


def locate(frame, label):
    # The selected label is vertically lower than its neighbor. Scan each
    # slot/row separately rather than OCR-ing the gold wallpaper as text.
    with Image.open(frame) as image:
        width,height=image.size
        rgb=image.convert("RGB")
    if label == "Password":
        windows=[(.36,.56,.61,.64)]
    else:
        windows=[(center-.078,y1,center+.078,y2)
                 for center in (.5,.61,.39)
                 for y1,y2 in ((.415,.455),(.448,.485))]
    results=[]
    for left,top,right,bottom in windows:
        bounds=int(left*width),int(top*height),int(right*width),int(bottom*height)
        crop=rgb.crop(bounds)
        for channel in (crop.getchannel("B"),crop.convert("L")):
            for scale,psm in ((3,7),(3,8),(2,11)):
                prepared=ImageOps.autocontrast(channel.resize(
                    (channel.width*scale,channel.height*scale),Image.Resampling.LANCZOS))
                data=io.BytesIO()
                prepared.save(data,format="PNG")
                raw=subprocess.check_output(["tesseract","stdin","stdout","--psm",str(psm),"tsv"],
                    input=data.getvalue(),stderr=subprocess.DEVNULL).decode()
                for row in csv.DictReader(io.StringIO(raw),delimiter="\t"):
                    if row["text"].strip() != label:
                        continue
                    x=bounds[0]+(int(row["left"])+int(row["width"])/2)/scale
                    y=bounds[1]+(int(row["top"])+int(row["height"])/2)/scale
                    if not any(abs(x-a)<width*.03 and abs(y-b)<height*.03 for a,b in results):
                        results.append((x,y))
                if results:
                    # Other windows overlap the same account, not a second
                    # identical account; labels must still match precisely.
                    return results[0] if len(results)==1 else None
    return None


if __name__ == "__main__":
    import sys
    for target in ("Astronaut","Cosmonaut","Password"):
        point=locate(sys.argv[1],target)
        assert point is not None, "Native OCR label not detected: "+target
        print("QA_GREETER_OCR_FIXTURE",target,point)
