import logging
import os
from typing import Annotated, Optional
import ctk
import vtk
import qt
import slicer
from slicer.i18n import tr as _
from slicer.i18n import translate
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
from slicer.parameterNodeWrapper import (
    parameterNodeWrapper,
    WithinRange,
)
import random
#
# OralSurgModuleHome
#
import csv
import json
import os
import re
from pydicom import dcmread

class OralSurgModuleHome(ScriptedLoadableModule):
    """Uses ScriptedLoadableModule base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = _("Oral Surgery Module Home")  
        self.parent.categories = [translate("qSlicerAbstractCoreModule", "Examples")]
        self.parent.dependencies = []  
        self.parent.contributors = ["Dimitris Trikeriotis (Gnathion)"]
        self.parent.helpText = _("""
To open the related modules.
See more information in <a href="https://github.com/organization/projectname#OralSurgModuleHome">module documentation</a>.
""")
        # TODO: replace with organization, grant and thanks
        self.parent.acknowledgementText = _("""
This file was originally developed by Jean-Christophe Fillion-Robin, Kitware Inc., Andras Lasso, PerkLab,
and Steve Pieper, Isomics, Inc. and was partially funded by NIH grant 3P41RR013218-12S1.
""")

 
#
# OralSurgModuleHomeParameterNode
#


@parameterNodeWrapper
class OralSurgModuleHomeParameterNode:
    pass
    


#
# OralSurgModuleHomeWidget
#


class DicomInspector:

        def __init__(self, ui):
            self.ui = ui
            self.selectedDicomFolder = None

        # --------------------------------------------------
        # 1. Select DICOM folder
        # --------------------------------------------------
        def selectDicomFolder(self):
            folder = qt.QFileDialog.getExistingDirectory(
                slicer.util.mainWindow(),
                "Select DICOM Folder"
            )

            if not folder:
                return

            self.selectedDicomFolder = folder


            self.run()


        import os
        from pydicom import dcmread

        def loadFirstDicom(self):
            if not self.selectedDicomFolder:
                qt.QMessageBox.warning(
                    slicer.util.mainWindow(),
                    "Error",
                    "No folder selected!"
                )
                return None, None

            for root, dirs, files in os.walk(self.selectedDicomFolder):
                for f in files:
                    path = os.path.join(root, f)

                    try:
                        ds = dcmread(path, force=True, stop_before_pixels=True)
                        return ds, f
                    except:
                        continue

            qt.QMessageBox.critical(
                slicer.util.mainWindow(),
                "Error",
                "No valid DICOM file found!"
            )
            return None, None
        
        def extractElements(self, dicom_set):
            elements = []

            for element in dicom_set:
                tag = f"({element.tag.group:04X},{element.tag.element:04X})"
                name = element.keyword if element.keyword else "Unknown"

                try:
                    value = str(element.value)
                except:
                    value = "N/A"

                elements.append((tag, name, value))

            return elements

        
        def showTable(self, elements, filename, dicom_set):

            patient = getattr(dicom_set, "PatientName", "Unknown")
            modality = getattr(dicom_set, "Modality", "Unknown")
            study = getattr(dicom_set, "StudyDate", "Unknown")

            dialog = qt.QDialog(slicer.util.mainWindow())
            dialog.setWindowTitle(f"{patient} | {modality} | {study}")

            layout = qt.QVBoxLayout(dialog)

            # Table
            table = qt.QTableWidget()
            table.setColumnCount(3)
            table.setHorizontalHeaderLabels(["Tag", "Name", "Value"])
            table.setRowCount(len(elements))

            for row, (tag, name, value) in enumerate(elements):
                table.setItem(row, 0, qt.QTableWidgetItem(tag))
                table.setItem(row, 1, qt.QTableWidgetItem(name))
                table.setItem(row, 2, qt.QTableWidgetItem(value))

            table.resizeColumnsToContents()
            layout.addWidget(table)

            # Save button
            saveBtn = qt.QPushButton("💾 Save to CSV")
            saveBtn.clicked.connect(lambda: self.saveCSV(elements, patient))
            layout.addWidget(saveBtn)

            dialog.resize(900, 600)
            dialog.exec_()

        
        def saveCSV(self, elements, patientName):

            slicer_base = slicer.app.slicerHome
            root_folder = os.path.join(slicer_base, "Dicoms")

            if not os.path.exists(root_folder):
                os.makedirs(root_folder)

            if not patientName:
                patientName = "UnknownPatient"

            patient_folder = os.path.join(root_folder, str(patientName))

            if not os.path.exists(patient_folder):
                os.makedirs(patient_folder)

            filepath = os.path.join(patient_folder, f"{patientName}.csv")

            if os.path.exists(filepath):
                reply = qt.QMessageBox.question(
                    slicer.util.mainWindow(),
                    "Overwrite?",
                    f"{filepath} exists. Overwrite?",
                    qt.QMessageBox.Yes | qt.QMessageBox.No
                )
                if reply == qt.QMessageBox.No:
                    return

            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Tag", "Name", "Value"])
                writer.writerows(elements)

            qt.QMessageBox.information(
                slicer.util.mainWindow(),
                "Saved",
                f"Saved to:\n{filepath}"
            )

            
            
        
        def run(self):

            dicom_set, filename = self.loadFirstDicom()

            if dicom_set is None:
                return

            elements = self.extractElements(dicom_set)

            self.showTable(elements, filename, dicom_set)




class OralSurgModuleHomeWidget(ScriptedLoadableModuleWidget, VTKObservationMixin):
    """Uses ScriptedLoadableModuleWidget base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    greek_to_latin = {
            'Α':'A','Β':'V','Γ':'G','Δ':'D','Ε':'E','Ζ':'Z','Η':'I','Θ':'Th',
            'Ι':'I','Κ':'K','Λ':'L','Μ':'M','Ν':'N','Ξ':'X','Ο':'O','Π':'P',
            'Ρ':'R','Σ':'S','Τ':'T','Υ':'Y','Φ':'F','Χ':'Ch','Ψ':'Ps','Ω':'O',
            'α':'a','β':'v','γ':'g','δ':'d','ε':'e','ζ':'z','η':'i','θ':'th',
            'ι':'i','κ':'k','λ':'l','μ':'m','ν':'n','ξ':'x','ο':'o','π':'p',
            'ρ':'r','σ':'s','ς':'s','τ':'t','υ':'y','φ':'f','χ':'ch','ψ':'ps','ω':'o',
            'ά':'a','έ':'e','ί':'i','ό':'o','ύ':'y','ή':'i','ώ':'o',
            'ϊ':'i','ΐ':'i','ϋ':'y','ΰ':'y'
        }

    def greek_to_latin_transliterate(self, text):
        return ''.join(self.greek_to_latin.get(ch, ch) for ch in text)
    

    def __init__(self, parent=None) -> None:
        """Called when the user opens the module the first time and the widget is initialized."""
        ScriptedLoadableModuleWidget.__init__(self, parent)
        VTKObservationMixin.__init__(self)  # needed for parameter node observation
        self.logic = None
        self._parameterNode = None
        self._parameterNodeGuiTag = None

    def setup(self) -> None:
        """Called when the user opens the module the first time and the widget is initialized."""
        ScriptedLoadableModuleWidget.setup(self)

        # Load widget from .ui file (created by Qt Designer).
        # Additional widgets can be instantiated manually and added to self.layout.
        uiWidget = slicer.util.loadUI(self.resourcePath("UI/OralSurgModuleHome.ui"))
        self.layout.addWidget(uiWidget)
        self.ui = slicer.util.childWidgetVariables(uiWidget)

        # Βρες το developer collapsible button
        self.ui.devCollapsible = self.layout.itemAt(0).widget()

        if isinstance(self.ui.devCollapsible, ctk.ctkCollapsibleButton):
            self.ui.devCollapsible.setProperty("collapsed", True) # το κλείνεις by default

        # Set scene in MRML widgets. Make sure that in Qt designer the top-level qMRMLWidget's
        # "mrmlSceneChanged(vtkMRMLScene*)" signal in is connected to each MRML widget's.
        # "setMRMLScene(vtkMRMLScene*)" slot.
        uiWidget.setMRMLScene(slicer.mrmlScene)

        # Create logic class. Logic implements all computations that should be possible to run
        # in batch mode, without a graphical user interface.
        self.logic = OralSurgModuleHomeLogic()

        # Connections

        # These connections ensure that we update parameter node when scene is closed
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.StartCloseEvent, self.onSceneStartClose)
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.EndCloseEvent, self.onSceneEndClose)

        # Buttons
        self.ui.osdataButton.connect("clicked(bool)", self.onosdataButton)
        self.ui.dentalsegmButton.connect("clicked(bool)", self.ondentalsegmButton)
        self.ui.dentimplimagButton.connect("clicked(bool)", self.ondentimplimagButton)
        self.ui.registemodButton.connect("clicked(bool)", self.onregistemodButton)
        self.ui.fastmodalButton.connect("clicked(bool)", self.onfastmodalButton)
        self.ui.virtualprButton.connect("clicked(bool)", self.onvirtualprButton)
        self.ui.genimplcrButton.connect("clicked(bool)", self.ongenimplcrButton)

        self.ui.surgicalguideButton.connect("clicked(bool)", self.onsurgiguideButton)

        self.ui.alldataButton.connect("clicked(bool)", self.onalldataButton)

        self.dicomInspector = DicomInspector(self.ui)

        # Button 1

        
        self.ui.voldefButton.connect("clicked(bool)", self.onvoldefButton)

        
        self.ui.selectFolderButton.clicked.connect(self.dicomInspector.selectDicomFolder)

      
        self.ui.selectdicomButton.connect('clicked(bool)', self.onselectdicomButton)        


        self.ui.volvolButton.connect("clicked(bool)", self.onvolvolButton)
        self.ui.volcropButton.connect("clicked(bool)", self.onvolcropButton)

        self.ui.dynmButton.connect("clicked(bool)", self.ondynmButton)
        self.ui.volrButton.connect("clicked(bool)", self.onvolrButton)
        self.ui.segeButton.connect("clicked(bool)", self.onsegeButton)
        


        self.dentimplicon()
        self.reglicon()
        self.virticon()
        self.genimpicon()
        self.fastmodalicon()
        self.dentsegmicon()
        self.osdataicon()
        self.voldefButtonicon()

        self.dynmButtonicon()
        self.volrButtonicon()
        self.segeButtonicon()

        self.alldataButtonicon()


        self.widescreenButton()
        self.custom1screenButton()
        self.redcreenButton()
        self.dscreenButton()

        self.volButtonicon() 
        self.cropButtonicon()
        self.surgigButtonicon()

        self.addFSPLayoutsSection()
        self.addFSPModulesExtensionsSection()
        self.reorderModulePanelSections()

  
        self.addFSPToolbar()
        
        
        settings = qt.QSettings()
        settings.setValue("Modules/DefaultModule", "OralSurgModuleHome")

        self.retrievepatient()
        self.ui.patientnamelabel.hide()

        self.dcmopenicon()
        self.dcmdosedataicon()

        self.ui.DicomStudyCollapsibleButton.setProperty("collapsed", True)
        self.ui.VolumesManagerCollapsibleButton.setProperty("collapsed", True)


        # Make sure parameter node is initialized (needed for module reload)
        self.initializeParameterNode()


    def retrievepatient(self):
        patient_itemList = []
        shNode = slicer.vtkMRMLSubjectHierarchyNode.GetSubjectHierarchyNode(slicer.mrmlScene)

        # Get all items in scene hierarchy
        allItemIDs = vtk.vtkIdList()
        shNode.GetItemChildren(shNode.GetSceneItemID(), allItemIDs, True)

        # Find first patient name
        patient_name = None
        for i in range(allItemIDs.GetNumberOfIds()):
            itemID = allItemIDs.GetId(i)
            level = shNode.GetItemLevel(itemID)
            if level == "Patient":
                patient_name = shNode.GetItemName(itemID)
                patient_itemList.append(patient_name)
                print(patient_itemList)
                break

        if not patient_itemList:
            logging.warning("Δεν υπάρχει εξέταση ασθενή! - No patient found in the current scene!")
            return None

        patientName = (patient_itemList[0])[:20]

        # Μετατροπή ελληνικών χαρακτήρων σε λατινικούς
        latinPatientName = self.greek_to_latin_transliterate(patientName)

        # Sanitize patient name for filesystem
        safePatientName = re.sub(r'[^A-Za-z0-9_\- ]+', '_', latinPatientName).strip()
        #print("Sanitized patient name:", safePatientName)

        return safePatientName

        # Update label in UI
        self.ui.patientnamelabel.setText(safePatientName)




    def onselectdicomButton(self):

        volume = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLScalarVolumeNode")
        if not volume:
            slicer.util.errorDisplay("Δεν υπάρχει CT για τον ασθενή! - No volume loaded for this patient!")
            return

        imageData = volume.GetImageData()
        if not imageData:
            slicer.util.errorDisplay("Δεν υπάρχουν εικόνες στην εξέταση! - Volume has no image data!")
            return

            

        tags = [
            "0008,1090",  # ManufacturerModelName
            "0018,1030",  #ProtocolName  
            "0028,0030",  # Pixel Spacing
            "0018,1150",  # Exposure Time
            "0018,1151",  # X-ray Tube Current
            "0018,1152",  # Exposure
            "0018,115E",  #ImageAndFluoroscopyAreaDoseProduct
            "0018,0060",  # KVP
            "0018,9345",  # CTDIvol
            "0019,1030",  # Private tag
            "0018,1110",  # Source to Detector Distance
            "0018,1111",  # Source to Patient Distance
            "0018,1100",  # Reconstruction Diameter
            "0018,9302",  # Acquisition Type
            "0018,9303",  # Acquisition Duration
            "0018,9305",  # Revolution Time
            "0018,1210",  # Kernel
            "0018,0050",  # Slice Thickness
            "0018,0088",  # Slice Spacing
            "0018,1164",  # Imager Pixel Spacing            
        ]

        # 🔹 Manual mapping (απλό & reliable)
        tag_names = {
            "0008,1090": "ManufacturerModelName",
            "0018,1030": "ProtocolName",            
            "0028,0030": "Pixel Spacing",
            "0018,1150": "Exposure Time (ms)",
            "0018,1151": "X-ray Tube Current (mA)",
            "0018,1152": "Exposure (mAs)",
            "0018,115E": "ImageAndFluoroscopyAreaDoseProduct",
            "0018,0060": "KVP",
            "0018,9345": "CTDIvol",
            "0019,1030": "DLP (private)",
            "0018,1110": "Source to Detector Distance",
            "0018,1111": "Source to Patient Distance",
            "0018,1100": "Reconstruction Diameter",
            "0018,9302": "Acquisition Type",
            "0018,9303": "Acquisition Duration",
            "0018,9305": "Revolution Time",
            "0018,1210": "Kernel",
            "0018,0050": "Slice Thickness",
            "0018,0088": "Slice Spacing",  
            "0018,1164": "Imager Pixel Spacing"             
        }

        instanceUIDs = volume.GetAttribute("DICOM.instanceUIDs")

        elements = []

        if instanceUIDs:
            uid = instanceUIDs.split()[0]


            dicom_struct = {                
                "scanner": {},
                "protocol": {},
                "xray": {},
                "dose": {},
                "geometry": {},
                "detector": {},
                "reconstruction": {},
                "private": {}
            }


            tag_category = {
                "0008,1090": ("scanner", "model"),
                "0018,1030": ("protocol", "name"),
                "0028,0030": ("detector", "pixel_spacing"),
                "0018,1150": ("xray", "exposure_time_ms"),
                "0018,1151": ("xray", "tube_current_mA"),
                "0018,1152": ("xray", "mAs"),
                "0018,0060": ("xray", "kVp"),
                "0018,115E": ("dose", "DAP"),
                "0018,9345": ("dose", "CTDIvol"),
                "0019,1030": ("private", "DLP"),
                "0018,1110": ("geometry", "source_detector_distance"),
                "0018,1111": ("geometry", "source_patient_distance"),
                "0018,1100": ("geometry", "recon_diameter"),
                "0018,9302": ("protocol", "acquisition_type"),
                "0018,9303": ("protocol", "acquisition_duration"),
                "0018,9305": ("protocol", "revolution_time"),
                "0018,1210": ("reconstruction", "kernel"),
                "0018,0050": ("reconstruction", "slice_thickness"),
                "0018,0088": ("reconstruction", "slice_spacing"),
                "0018,1164": ("detector", "imager_pixel_spacing"),
                
            }

            

            for tag in tags:
                value = slicer.dicomDatabase.instanceValue(uid, tag)
                name = tag_names.get(tag, "Unknown")

                # handle empty values
                if not value:
                    value = "N/A"

                elements.append((tag, name, value))

                if tag in tag_category:
                    category, key = tag_category[tag]
                    dicom_struct[category][key] = value


            derived = {}

            try:
                mA = float(dicom_struct["xray"].get("tube_current_mA", 0))
                t = float(dicom_struct["xray"].get("exposure_time_ms", 0)) / 1000

                derived["mAs_estimated"] = mA * t
                slicer.util.infoDisplay(str(derived))
                
                
                print(derived)
            except:
                pass                   

        # --- Create popup dialog ---
        dialog = qt.QDialog(slicer.util.mainWindow())
        dialog.setWindowTitle("DICOM Selected Metadata")
        layout = qt.QVBoxLayout(dialog)

        # Table
        table = qt.QTableWidget(dialog)
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(["Tag", "Name", "Value"])
        layout.addWidget(table)

        table.setRowCount(len(elements))

        for row, (tag, name, value) in enumerate(elements):
            table.setItem(row, 0, qt.QTableWidgetItem(tag))
            table.setItem(row, 1, qt.QTableWidgetItem(name))
            table.setItem(row, 2, qt.QTableWidgetItem(str(value)))

        table.resizeColumnsToContents()
        table.resizeRowsToContents()

        dialog.resize(500, 300)
        dialog.setMinimumSize(400, 250)

        dialog.exec()

            

        slicer_base = slicer.app.slicerHome
        # Κεντρικός φάκελος
                   
        folder = os.path.join(slicer_base, "SelectDicoms_Tags")
        print(folder)

        if not os.path.exists(folder):
            os.makedirs(folder)
            print("Created root Dicoms folder:", folder)

        # Υποφάκελος ασθενή

        patientName = self.retrievepatient()
        if not patientName:
            slicer.util.infoDisplay("No patient found")




        patient_folder = os.path.join(folder, patientName)
        if not os.path.exists(patient_folder):
            os.makedirs(patient_folder)
            print("Created patient folder:", patient_folder)
        else:
            print("Using existing patient folder:", patient_folder)

        # CSV filename (μπορείς να βάλεις και timestamp για πολλά αρχεία)
        filepath = os.path.join(patient_folder, patientName + ".csv")

        # Αν υπάρχει ήδη, ρώτα τον χρήστη
        if os.path.exists(filepath):
            reply = qt.QMessageBox.question(
                slicer.util.mainWindow(),
                "File Exists",
                f"Το αρχείο (The file):\n{filepath}\nυπάρχει ήδη.\n\nΝα αντικατασταθεί (Do you want to overwrite it)?",
                qt.QMessageBox.Yes | qt.QMessageBox.No
            )
            if reply == qt.QMessageBox.No:
                return  # cancel if user does not want overwrite

        # Αποθήκευση σε CSV
        with open(filepath, "w", newline='', encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Tag", "Name", "Value"])  # header
            writer.writerows(elements)

        qt.QMessageBox.information(
            slicer.util.mainWindow(),
            "Saved",
            f"CSV saved to:\n{filepath}"
        )



        json_path = os.path.join(patient_folder, patientName + ".json")

        with open(json_path, "w", encoding="utf-8") as jf:
            json.dump({
                "dicom": dicom_struct,
                "derived": derived
            }, jf, indent=4)
 

    def Model_to_HR(self):
        

        def Create_Model_Segmentation(modelNode):
            """
            Δημιουργεί Segmentation στα 0.1mm ακριβώς, υπολογίζοντας αυτόματα 
            την κλίμακα από το αρχικό Volume.
            """
            if not modelNode:
                return None, None

            # 1. Εύρεση του αρχικού Volume
            originalVolume = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLScalarVolumeNode")
            if not originalVolume:
                print("Δεν βρέθηκε Scalar Volume στη σκηνή.")
                return None, None

            # --- ΔΥΝΑΜΙΚΟΣ ΥΠΟΛΟΓΙΣΜΟΣ SPACING ---
            # Παίρνουμε το τρέχον spacing (συνήθως 0.3mm - 0.4mm στα CBCT)
            originalSpacing = originalVolume.GetSpacing()[0] 
            targetSpacing = 0.1
            
            # Τύπος: Scale = Στόχος / Αρχικό
            scaleFactor = targetSpacing / originalSpacing
            
            print(f"--- Volume Analysis ---")
            print(f"Ορiginal Spacing: {originalSpacing:.4f} mm")
            print(f"rget Spacing: {targetSpacing:.1f} mm")
            print(f"Calculated Scale Factor: {scaleFactor:.4f}")
            # ---------------------------------------

            # 2. Δημιουργία ROI γύρω από το μοντέλο
            roiNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsROINode", "Temp_Crop_ROI")
            roiNode.GetDisplayNode().SetVisibility(False)
            
            bounds = [0.0] * 6
            modelNode.GetBounds(bounds)
            center = [(bounds[0]+bounds[1])/2, (bounds[2]+bounds[3])/2, (bounds[4]+bounds[5])/2]
            # Περιθώριο 5mm για να μην "κόψουμε" άκρες
            radius = [(bounds[1]-bounds[0])/2 + 5, (bounds[3]-bounds[2])/2 + 5, (bounds[5]-bounds[4])/2 + 5]
            
            roiNode.SetXYZ(center)
            roiNode.SetRadiusXYZ(radius)

            # 3. Crop Volume Logic
            cropVolumeLogic = slicer.modules.cropvolume.logic()
            cropParameters = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLCropVolumeParametersNode")
            cropParameters.SetInputVolumeNodeID(originalVolume.GetID())
            cropParameters.SetROINodeID(roiNode.GetID())

            volumeName = f"{modelNode.GetName()}_Vol_0.1mm"
            croppedVolume = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLScalarVolumeNode", volumeName)
            cropParameters.SetOutputVolumeNodeID(croppedVolume.GetID())
            
            # Εφαρμογή του δυναμικού scale
            cropParameters.SetSpacingScalingConst(scaleFactor)
            cropParameters.SetInterpolationMode(slicer.vtkMRMLCropVolumeParametersNode.InterpolationLinear)
            
            cropVolumeLogic.Apply(cropParameters)
            slicer.app.processEvents()

            # 4. Δημιουργία Segmentation
            segName = f"{modelNode.GetName()}_Segmentation"
            segmentationNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode", segName)
            segmentationNode.SetReferenceImageGeometryParameterFromVolumeNode(croppedVolume)

            # Import Model to Seg
            slicer.modules.segmentations.logic().ImportModelToSegmentationNode(modelNode, segmentationNode)

            # Μετονομασία του segment μέσα στο node
            segmentId = segmentationNode.GetSegmentation().GetSegmentIdBySegmentName(modelNode.GetName())
            if segmentId:
                segmentationNode.GetSegmentation().GetSegment(segmentId).SetName(f"{modelNode.GetName()}_0.1")

            # Καθαρισμός βοηθητικών nodes από τη σκηνή
            slicer.mrmlScene.RemoveNode(roiNode)
            slicer.mrmlScene.RemoveNode(cropParameters)

            slicer.util.selectModule("SegmentEditor")
                
            #segmentationNode = slicer.util.getNode('Surgical_Guide_Design')
                
            segmentEditorWidget = slicer.modules.segmenteditor.widgetRepresentation().self().editor
            segmentEditorWidget.setSegmentationNode(segmentationNode)        
            segmentationNode.CreateClosedSurfaceRepresentation()        
            segmentationNode.GetDisplayNode().SetVisibility(True)     

            print(f"Επιτυχία: Δημιουργήθηκε το {segName} με spacing {croppedVolume.GetSpacing()[0]:.2f}mm")
            return segmentationNode, croppedVolume

        # --- UI ΚΑΙ ΕΚΤΕΛΕΣΗ ---

        dialog = qt.QDialog(slicer.util.mainWindow())
        dialog.setWindowTitle("Επιλεγμένο Μοντέλο - Υψηλή Ανάλυση")
        dialog.setMinimumWidth(350)
        layout = qt.QVBoxLayout(dialog)

        nodeSelector = slicer.qMRMLNodeComboBox()
        nodeSelector.nodeTypes = ["vtkMRMLModelNode"]
        nodeSelector.selectNodeUponCreation = True
        nodeSelector.addEnabled = False     
        nodeSelector.removeEnabled = False  
        nodeSelector.noneEnabled = False   
        nodeSelector.setMRMLScene(slicer.mrmlScene)
        
        layout.addWidget(qt.QLabel("Επιλέξτε Μοντέλο για επεξεργασία:"))
        layout.addWidget(nodeSelector)

        okButton = qt.QPushButton("Έναρξη Επεξεργασίας")
        layout.addWidget(okButton)



        def onOkPressed():
            selectedNode = nodeSelector.currentNode()
            if selectedNode:
                dialog.accept()
                # Κλήση της συνάρτησης
                segNode, volNode = Create_Model_Segmentation(selectedNode)
                
                if segNode:
                    # Σύνδεση με τον Segment Editor αυτόματα
                    editorWidget = slicer.modules.segmenteditor.widgetRepresentation().self().editor
                    editorWidget.setSegmentationNode(segNode)
                    editorWidget.setSourceVolumeNode(volNode)
                    print("O Segment Editor είναι έτοιμος!")
            else:
                print("Παρακαλώ επιλέξτε ένα μοντέλο.")

        okButton.clicked.connect(onOkPressed)
        dialog.exec_()





    def AImodelsCreate(self):
            
            # Get the source segmentation node
            
           
            sourceSeg = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLSegmentationNode")
            print(sourceSeg.GetName())

            sourceSeg.GetDisplayNode().SetVisibility(False)
            

            # List of segment names to copy
            segmentNames = ['Maxilla & Upper Skull', 'Mandible', 'Upper Teeth', 'Lower Teeth', 'Mandibular canal', 'Upper Mucosa', 'Lower Mucosa']


            # --- Safety: remove any previous SelectedSegments before creating a new one ---
            try:
                old = slicer.util.getNode('SelectedSegments')
                slicer.mrmlScene.RemoveNode(old)
                print("Old SelectedSegments removed")
            except slicer.util.MRMLNodeNotFoundException:
                pass


            # Create a new segmentation node to hold the selected segments
            destSeg = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLSegmentationNode', 'SelectedSegments')

            # Copy the selected segments to the new creegmentation
            for segmentName in segmentNames:
                segmentId = sourceSeg.GetSegmentation().GetSegmentIdBySegmentName(segmentName)
                if segmentId:
                    removeFromSource = False  # Set to True if you want to remove the segment from the source
                    destSeg.GetSegmentation().CopySegmentFromSegmentation(sourceSeg.GetSegmentation(), segmentId, removeFromSource)
                else:
                    print(f"Segment '{segmentName}' not found in the source segmentation.")

            # Export the selected segments to models
            shNode = slicer.mrmlScene.GetSubjectHierarchyNode()

            exportFolderItemId = self.getOrCreateExportFolder(shNode, "DentalSegmentator_Models")
            
            #exportFolderItemId = shNode.CreateFolderItem(shNode.GetSceneItemID(), "DentalSegmentator_Models")

            
            slicer.modules.segmentations.logic().ExportAllSegmentsToModels(destSeg, exportFolderItemId)

            # --- Remove any auto-created SelectedSegments segmentation ---
            for node in slicer.util.getNodesByClass('vtkMRMLSegmentationNode'):
                if node.GetName() == 'SelectedSegments':
                    slicer.mrmlScene.RemoveNode(node)
                    print("Removed auto-created SelectedSegments")
                    
                    

            node1=slicer.util.getNode('Maxilla & Upper Skull')
            modelDisplayNode = node1.GetDisplayNode()
            modelDisplayNode.SetColor(0.2,0.5,1)
            modelDisplayNode.SetOpacity(0.4)


            node2=slicer.util.getNode('Mandible')
            modelDisplayNode = node2.GetDisplayNode()
            modelDisplayNode.SetColor(0.2,0.5,1)
            modelDisplayNode.SetOpacity(0.4)

            node3=slicer.util.getNode('Upper Teeth')
            modelDisplayNode = node3.GetDisplayNode()
            modelDisplayNode.SetColor(0,1,0)      
            modelDisplayNode.SetOpacity(1.0)

            node4=slicer.util.getNode('Lower Teeth')
            modelDisplayNode = node4.GetDisplayNode()
            modelDisplayNode.SetColor(1,0,1)      
            modelDisplayNode.SetOpacity(1.0)

            node5=slicer.util.getNode('Mandibular canal')
            modelDisplayNode = node5.GetDisplayNode()
            modelDisplayNode.SetColor(1,1,0)
            modelDisplayNode.SetOpacity(1.0)

            node6=slicer.util.getNode('Upper Mucosa')
            modelDisplayNode = node6.GetDisplayNode()
            modelDisplayNode.SetColor(1,0.3,0)
            modelDisplayNode.SetOpacity(1.0)

            node7=slicer.util.getNode('Lower Mucosa')
            modelDisplayNode = node7.GetDisplayNode()
            modelDisplayNode.SetColor(1,0.3,0)
            modelDisplayNode.SetOpacity(1.0)

            print(f"Selected segments exported to models under folder 'DentalSegmentator_Models'!")
            #self.FilterTreeItems_6()



    def getOrCreateExportFolder(self, shNode, folderName="DentalSegmentator_Models"):
            """
            Returns the item ID of the export folder in SubjectHierarchy.
            Creates the folder only if it doesn't exist.
            """
            sceneItemID = shNode.GetSceneItemID()
            childIDs = vtk.vtkIdList()
            shNode.GetItemChildren(sceneItemID, childIDs)

            for i in range(childIDs.GetNumberOfIds()):
                childID = childIDs.GetId(i)
                if shNode.GetItemName(childID) == folderName:
                    print(f"Folder '{folderName}' already exists → reusing")
                    return childID  # reuse existing

            # If not found → create it
            folderItemId = shNode.CreateFolderItem(sceneItemID, folderName)
            #print(f"Created new folder: {folderName}")
            return folderItemId


    def ondynmButton(self):
        slicer.util.selectModule("DynamicModeler")

    def onvolrButton(self):
        slicer.util.selectModule("VolumeRendering")       

    def onsegeButton(self):
        slicer.util.selectModule("SegmentEditor")


    def dcmopenicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "dcmopen.png"))        
        self.ui.selectFolderButton.setIcon(icon)


    def dcmdosedataicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "dcmrad.png"))        
        self.ui.selectdicomButton.setIcon(icon)        


    def volButtonicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "vol.png"))        
        self.ui.volvolButton.setIcon(icon)

    def cropButtonicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "crop.png"))        
        self.ui.volcropButton.setIcon(icon)        


    def dynmButtonicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "dm.png"))        
        self.ui.dynmButton.setIcon(icon)

    def volrButtonicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "volrend.png"))        
        self.ui.volrButton.setIcon(icon)

    def segeButtonicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "se.png"))        
        self.ui.segeButton.setIcon(icon)

     
    def onosdataButton(self):
        slicer.util.selectModule("OralSurgData")
        slicer.util.reloadScriptedModule("OralSurgData")


    def alldataButtonicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "dat.png"))        
        self.ui.alldataButton.setIcon(icon)

    def onvoldefButton(self):        
              
        slicer.util.selectModule("VolumeDefacing")
        self.logic.Volume_Deface_Layout()  
       #slicer.util.reloadScriptedModule("VolumeDefacing")  
        
    
    def osdataicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hoOSdata.png"))        
        self.ui.osdataButton.setIcon(icon)

    def widescreenButton(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hows.png"))        
        #self.ui.widescreenButton.setIcon(icon)


    def custom1screenButton(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hocs.png"))
        #self.ui.custom1screenButton.setIcon(icon)

    def redcreenButton(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hored.png"))
        #self.ui.redcreenButton.setIcon(icon)

    def dscreenButton(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "ho3d.png"))
        #self.ui.dscreenButton.setIcon(icon)


    def surgigButtonicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "guide.png"))
        self.ui.surgicalguideButton.setIcon(icon)
        

    def onvolrendButton(self):
        slicer.util.selectModule("VolumeRendering")
        

    def onwidescreenButton(self):
        slicer.app.layoutManager().setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutConventionalWidescreenView)

    def onredcreenButton(self):
        slicer.app.layoutManager().setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutOneUpRedSliceView)

    def ondscreenButton(self):
        slicer.app.layoutManager().setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutOneUp3DView)        
 
    def dentimplicon(self):
        slicer_base = slicer.app.slicerHome        
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hoDentImplIm.png"))
        self.ui.dentimplimagButton.setIcon(icon)

    def dentsegmicon(self):
        slicer_base = slicer.app.slicerHome        
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hodentsegm.png"))
        self.ui.dentalsegmButton.setIcon(icon)        

    def reglicon(self):
        slicer_base = slicer.app.slicerHome        
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hoRegisterMod.png"))
        self.ui.registemodButton.setIcon(icon)

    def voldefButtonicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "defacing.png"))        
        self.ui.voldefButton.setIcon(icon)  
        
        
    def fastmodalicon(self):
        slicer_base = slicer.app.slicerHome
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hoFastModAlign.png"))
        self.ui.fastmodalButton.setIcon(icon)        

    def virticon(self):
        slicer_base = slicer.app.slicerHome        
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hoVirtualPr.png"))
        self.ui.virtualprButton.setIcon(icon)

    def genimpicon(self):
        slicer_base = slicer.app.slicerHome        
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "hoGenIImplCr.png"))
        self.ui.genimplcrButton.setIcon(icon) 

    def onhomeButton(self):
        slicer.util.selectModule("OralSurgModuleHome")
        #slicer.util.reloadScriptedModule("OralSurgModuleHome")


    def ondentalsegmButton(self):
        slicer.util.selectModule("DentalSegmentator")
        #slicer.util.reloadScriptedModule("DentalSegmentator")

    def ondentimplimagButton(self):
        slicer.util.selectModule("DentImplImaging")
        #slicer.util.reloadScriptedModule("DentImplImaging")

    def onregistemodButton(self):
        slicer.util.selectModule("RegisterModule")
        #slicer.util.reloadScriptedModule("RegisterModule")

    def onfastmodalButton(self):
        slicer.util.selectModule("FastModelAlign")
        #slicer.util.reloadScriptedModule("FastModelAlign")

    def onvirtualprButton(self):
        slicer.util.selectModule("VirtualProsth")
        #slicer.util.reloadScriptedModule("VirtualProsth")

    def ongenimplcrButton(self):
        slicer.util.selectModule("GenericImplCreator")
        #slicer.util.reloadScriptedModule("GenericImplCreator")

    def onsegmeditButton(self):
        slicer.util.selectModule("SegmentEditor")
       #slicer.util.reloadScriptedModule("SegmentEditor")

    def ondynmodButton(self):
        slicer.util.selectModule("DynamicModeler")
       #slicer.util.reloadScriptedModule("DynamicModeler")


    def onvolvolButton(self):
        slicer.util.selectModule("Volumes")
       #slicer.util.reloadScriptedModule("Volumes")


    def onvolcropButton(self):
        slicer.util.selectModule("CropVolume")
       #slicer.util.reloadScriptedModule("CropVolume")   


    def openDICOMBrowser(self):
        slicer.util.selectModule("DICOM")

    def openDATABrowser(self):
        slicer.util.openAddDataDialog()

    def onsurgiguideButton(self):
        self.ondscreenButton()
        
        slicer.util.selectModule("SurgicalGuide")
        

        
    def onalldataButton(self):
        slicer.util.selectModule("Data")
           #slicer.util.reloadScriptedModule("Data")
    


    def customlayout1(self):        
        
   
        # Define a custom layout with 3D, Axial, Red, and Yellow slices
        customLayout = """
        <layout type="horizontal" split="true">

            <item>
                <layout type="vertical">
                    <item>
                        <view class="vtkMRMLSliceNode" singletontag="Axial">
                            <property name="orientation" action="default">Axial</property>
                            <property name="viewlabel" action="default">A</property>
                        </view>
                    </item>
                    <item>
                        <view class="vtkMRMLSliceNode" singletontag="Yellow">
                            <property name="orientation" action="default">Sagittal</property>
                            <property name="viewlabel" action="default">Y</property>
                        </view>
                    </item>
                </layout>
            </item>
            
            <item>
                <view class="vtkMRMLViewNode" singletontag="1">
                    <property name="viewlabel" action="default">3D</property>
                </view>
            </item>
            
            <item>
                <view class="vtkMRMLSliceNode" singletontag="Red">
                    <property name="orientation" action="default">Axial</property>
                    <property name="viewlabel" action="default">R</property>
                </view>
            </item>
            
        </layout>
        """

        # Register the custom layout
        layoutManager = slicer.app.layoutManager()
        customLayoutId = random.randint(502, 5000)  # Ensure it doesn't conflict with existing layouts
        layoutManager.layoutLogic().GetLayoutNode().AddLayoutDescription(customLayoutId, customLayout)

        # Switch to the custom layout
        layoutManager.setLayout(customLayoutId)

        # Adjust slice visibility
        redSliceWidget = layoutManager.sliceWidget("Red")
        yellowSliceWidget = layoutManager.sliceWidget("Yellow")

        if redSliceWidget:
            redSliceWidget.sliceLogic().FitSliceToAll()

        if yellowSliceWidget:
            yellowSliceWidget.sliceLogic().FitSliceToAll()

        # Configure the axial view
        currentVolume = slicer.util.getNode('vtkMRMLScalarVolumeNode*')
        axialSliceWidget = layoutManager.sliceWidget("Axial")

        if axialSliceWidget and currentVolume:
            axialSliceLogic = axialSliceWidget.sliceLogic()
            axialSliceLogic.GetSliceCompositeNode().SetBackgroundVolumeID(currentVolume.GetID())
            axialSliceLogic.FitSliceToAll() 
        



    def addFSPLayoutsSection(self):
        import ctk

        mainWindow = slicer.util.mainWindow()
        modulePanel = mainWindow.findChild("qSlicerModulePanel")
        panelLayout = modulePanel.layout()   # αυτό είναι QGridLayout

        # Δημιουργία collapsible section
        self.layoutsSection = ctk.ctkCollapsibleButton()
        self.layoutsSection.text = "FSP Home and Layouts"
        self.layoutsSection.collapsed = False
        

        # Layout για τα κουμπιά
        buttonLayout = qt.QHBoxLayout(self.layoutsSection)

        # Home button
        btnhome = qt.QPushButton()
        btnhome.setIcon(qt.QIcon(self.resourcePath("Icons/OralSurgModuleHome.png")))
        btnhome.toolTip = "FSP Home"
        btnhome.clicked.connect(self.onhomeButton)
        buttonLayout.addWidget(btnhome)

        # Wide layout button
        btnWide = qt.QPushButton()
        btnWide.setIcon(qt.QIcon(self.resourcePath("Icons/hows.png")))
        btnWide.toolTip = "Wide Screen Layout"
        btnWide.clicked.connect(self.onwidescreenButton)
        buttonLayout.addWidget(btnWide)

        # Custom layout button
        btnCustom = qt.QPushButton()
        btnCustom.setIcon(qt.QIcon(self.resourcePath("Icons/hocs.png")))
        btnCustom.toolTip = "Custom Layout"
        btnCustom.clicked.connect(self.customlayout1)
        buttonLayout.addWidget(btnCustom)

        # 3D only
        btn3D = qt.QPushButton()
        btn3D.setIcon(qt.QIcon(self.resourcePath("Icons/ho3d.png")))
        btn3D.toolTip = "3D Only layout"
        btn3D.clicked.connect(self.ondscreenButton)
        buttonLayout.addWidget(btn3D)

        # Red slice only
        btnRed = qt.QPushButton()
        btnRed.setIcon(qt.QIcon(self.resourcePath("Icons/hored.png")))
        btnRed.toolTip = "Red Slice Only Layout"
        btnRed.clicked.connect(self.onredcreenButton)
        buttonLayout.addWidget(btnRed)


        panelLayout.addWidget(self.layoutsSection)


    def addFSPModulesExtensionsSection(self):
        import ctk

        mainWindow = slicer.util.mainWindow()
        modulePanel = mainWindow.findChild("qSlicerModulePanel")
        panelLayout = modulePanel.layout()

        # Δημιουργία collapsible section
        self.menuSection = ctk.ctkCollapsibleButton()
        self.menuSection.text = "FSP Modules and Extensions"
        self.menuSection.collapsed = True

        buttonLayout = qt.QGridLayout(self.menuSection)


 
        # Dicom Folder button
        dcmfold = qt.QPushButton()
        dcmfold.setIcon(qt.QIcon(self.resourcePath("Icons/dcmopen.png")))
        dcmfold.toolTip = "DICOM Study Metadata"
        dcmfold.clicked.connect(self.dicomInspector.selectDicomFolder)
        buttonLayout.addWidget(dcmfold,0,0)



        # Dose Related button
        dcmrd = qt.QPushButton()
        dcmrd.setIcon(qt.QIcon(self.resourcePath("Icons/dcmrad.png")))
        dcmrd.toolTip = "Dose Related Metadata"
        dcmrd.clicked.connect(self.onselectdicomButton)
        buttonLayout.addWidget(dcmrd,0,1)    



        # Dental Imaging button
        dentimg = qt.QPushButton()
        dentimg.setIcon(qt.QIcon(self.resourcePath("Icons/hoDentImplIm.png")))
        dentimg.toolTip = "Dental Implant Imaging"
        dentimg.clicked.connect(self.ondentimplimagButton)
        buttonLayout.addWidget(dentimg,0,2)    

        # Registration button
        regi = qt.QPushButton()
        regi.setIcon(qt.QIcon(self.resourcePath("Icons/hoRegisterMod.png")))
        regi.toolTip = "Registration Module"
        regi.clicked.connect(self.onregistemodButton)
        buttonLayout.addWidget(regi,0,3)  

        
        # Prosthetics button
        virtpr = qt.QPushButton()
        virtpr.setIcon(qt.QIcon(self.resourcePath("Icons/hoVirtualPr.png")))
        virtpr.toolTip = "Virtual Prosthetics"
        virtpr.clicked.connect(self.onvirtualprButton)
        buttonLayout.addWidget(virtpr,0,4)    

        # Implant Creator button
        genimp = qt.QPushButton()
        genimp.setIcon(qt.QIcon(self.resourcePath("Icons/hoGenIImplCr.png")))
        genimp.toolTip = "Generic Implant Creator"
        genimp.clicked.connect(self.ongenimplcrButton)
        buttonLayout.addWidget(genimp,1,0)    

        # FSP data button
        dat = qt.QPushButton()
        dat.setIcon(qt.QIcon(self.resourcePath("Icons/hoOSData.png")))
        dat.toolTip = "FSP Data"
        dat.clicked.connect(self.onosdataButton)
        buttonLayout.addWidget(dat,1,1)


        # Volumes button
        btnvolsrend = qt.QPushButton()
        btnvolsrend.setIcon(qt.QIcon(self.resourcePath("Icons/vol.png")))
        btnvolsrend.toolTip = "Volumes"
        btnvolsrend.clicked.connect(self.onvolvolButton)
        buttonLayout.addWidget(btnvolsrend,1,2)
        
        
        # Volume Rendering button
        btnvolrend = qt.QPushButton()
        btnvolrend.setIcon(qt.QIcon(self.resourcePath("Icons/volrend.png")))
        btnvolrend.toolTip = "Volume Rendering"
        btnvolrend.clicked.connect(self.onvolrendButton)
        buttonLayout.addWidget(btnvolrend,1,3)

        # Volume Defacing button
        btnvoldef = qt.QPushButton()
        btnvoldef.setIcon(qt.QIcon(self.resourcePath("Icons/defacing.png")))
        btnvoldef.toolTip = "Volume Defacing"
        btnvoldef.clicked.connect(self.onvoldefButton)
        buttonLayout.addWidget( btnvoldef,1,4)


        # Crop Volume button
        btncrvolrend = qt.QPushButton()
        btncrvolrend.setIcon(qt.QIcon(self.resourcePath("Icons/crop.png")))
        btncrvolrend.toolTip = "Crop Volume"
        btncrvolrend.clicked.connect(self.onvolcropButton)
        buttonLayout.addWidget(btncrvolrend,2,0)
        

        # Dental Segmentator button
        dentsegm = qt.QPushButton()
        dentsegm.setIcon(qt.QIcon(self.resourcePath("Icons/hoDentSegm.png")))
        dentsegm.toolTip = "Dental Segmentator"
        dentsegm.clicked.connect(self.ondentalsegmButton)
        buttonLayout.addWidget(dentsegm,2,1)


        #Dental Segmentator Segments to Models button
        segmmod = qt.QPushButton()
        segmmod.setIcon(qt.QIcon(self.resourcePath("Icons/stom.png")))
        segmmod.toolTip = "AI Segments to Models"
        segmmod.clicked.connect(self.AImodelsCreate)
        buttonLayout.addWidget(segmmod,2,2)
        

        # Fast model align button
        fastm = qt.QPushButton()
        fastm.setIcon(qt.QIcon(self.resourcePath("Icons/hoFastModAlign.png")))
        fastm.toolTip = "Fast Model Align"
        fastm.clicked.connect(self.onfastmodalButton)
        buttonLayout.addWidget(fastm,2,3)

        #Segment Editor button
        segmed = qt.QPushButton()
        segmed.setIcon(qt.QIcon(self.resourcePath("Icons/se.png")))
        segmed.toolTip = "Segment Editor"
        segmed.clicked.connect(self.onsegmeditButton)
        buttonLayout.addWidget(segmed,2,4)    

        
        # Surgical Guide button
        guid = qt.QPushButton()
        guid.setIcon(qt.QIcon(self.resourcePath("Icons/guide.png")))
        guid.toolTip = "Surgical Guide"
        guid.clicked.connect(self.onsurgiguideButton)
        buttonLayout.addWidget(guid,3,0)


        # Dynamic Modeler button
        dynm = qt.QPushButton()
        dynm.setIcon(qt.QIcon(self.resourcePath("Icons/dm.png")))
        dynm.toolTip = "Dynamic Modeler"
        dynm.clicked.connect(self.ondynmodButton)
        buttonLayout.addWidget(dynm,3,1)

        # Dynamic Modeler button
        alld = qt.QPushButton()
        alld.setIcon(qt.QIcon(self.resourcePath("Icons/dat.png")))
        alld.toolTip = "All Data"
        alld.clicked.connect(self.onalldataButton)
        buttonLayout.addWidget(alld,3,2)

        

      # Τοποθέτηση ΠΑΝΩ από το module UI (κάτω από το Layouts)
        panelLayout.addWidget(self.menuSection)



    def reorderModulePanelSections(self):
        mainWindow = slicer.util.mainWindow()
        modulePanel = mainWindow.findChild("qSlicerModulePanel")
        layout = modulePanel.layout()  # QGridLayout

        # Η σειρά που θέλεις
        desiredOrder = [
            #"Help & Acknowledgement",
            #"Reload & Test",
            "FSP Home and Layouts",
            "FSP Modules and Extensions",
            None  # το UI του module (το αφήνουμε τελευταίο)
        ]

        # Βρες όλα τα widgets του panel
        widgets = []
        for row in range(layout.rowCount()):
            item = layout.itemAtPosition(row, 0)
            if item:
                w = item.widget()
                widgets.append(w)

        # Φτιάξε dictionary: τίτλος -> widget
        widgetMap = {}
        for w in widgets:
            title = None
            if hasattr(w, "text"):
                title = w.text
            widgetMap[title] = w

        # Καθάρισε το layout
        for w in widgets:
            layout.removeWidget(w)

        # Ξαναβάλε τα widgets με τη σειρά που θέλεις
        row = 0
        for title in desiredOrder:
            if title in widgetMap:
                layout.addWidget(widgetMap[title], row, 0)
                row += 1

        # Βάλε ό,τι περίσσεψε (π.χ. UI module)
        for w in widgets:
            if w not in widgetMap.values():
                layout.addWidget(w, row, 0)
                row += 1



    def addFSPToolbar(self):
        mainWindow = slicer.util.mainWindow()

        # Δημιουργία νέου toolbar
        self.osToolbar = qt.QToolBar("FSP ToolBar")
        self.osToolbar.setObjectName("FSPToolbar")

        # Προσθήκη στο main window
        mainWindow.addToolBar(self.osToolbar)


        

        # --- Home button ---

        actionHome = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/OralSurgModuleHome.png")), "FSP Home")
        actionHome.triggered.connect(self.onhomeButton)

        # --- Layout buttons ---
        actionWide = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hows.png")), "Wide Screen Layout")
        actionWide.triggered.connect(self.onwidescreenButton)

        actionCustom = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hocs.png")), "Custom Layout")
        actionCustom.triggered.connect(self.customlayout1)

        action3D = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/ho3d.png")), "3D Only layout")
        action3D.triggered.connect(self.ondscreenButton)
        
        actionRed = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hored.png")), "Red Slice Only Layout")
        actionRed.triggered.connect(self.onredcreenButton)

        # --- Menu buttons (modules) ---    

        actionDcmfold = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/dcmopen.png")), "DICOM Study Metadata")
        actionDcmfold.triggered.connect(self.dicomInspector.selectDicomFolder)
        
        
        actiondcrd = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/dcmrad.png")), "Dose Related Metadata")
        actiondcrd.triggered.connect(self.onselectdicomButton)


        actionImpl = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hoDentImplIm.png")), "Dental Implant Imaging")
        actionImpl.triggered.connect(self.ondentimplimagButton)
        
        
        actionReg = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hoRegisterMod.png")), "Registration Module")
        actionReg.triggered.connect(self.onregistemodButton)

        actionPr = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hoVirtualPr.png")), "Virtual Prosthetics")
        actionPr.triggered.connect(self.onvirtualprButton)


        actionGen = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hoGenIImplCr.png")), "Generic Implant Creator")
        actionGen.triggered.connect(self.ongenimplcrButton)


        actionData = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hoOSdata.png")), "FSP Data")
        actionData.triggered.connect(self.onosdataButton)


        # --- Menu buttons (extensions) ---
        

        actionvolvol = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/vol.png")), "Volumes")
        actionvolvol.triggered.connect(self.onvolvolButton)  


        actionVol = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/volrend.png")), "Volume Rendering")
        actionVol.triggered.connect(self.onvolrButton)

        actioncropvol = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/crop.png")), "Crop Volume")
        actioncropvol.triggered.connect(self.onvolcropButton)

        actiondefvol = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/defacing.png")), "Volume Defacing")
        actiondefvol.triggered.connect(self.onvoldefButton)


        actionSeg = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hoDentSegm.png")), "Dental Segmentator")
        actionSeg.triggered.connect(self.ondentalsegmButton)

        actionSegtoMod = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/stom.png")), "AI Segments to Models")
        actionSegtoMod.triggered.connect(self.AImodelsCreate)


        actionFast = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/hoFastModAlign.png")), "Fast Model Align")
        actionFast.triggered.connect(self.onfastmodalButton)


        actionSed = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/se.png")), "Segment Editor")
        actionSed.triggered.connect(self.onsegeButton)
        

        actionRes = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/res.png")), "Model to HR Segmentation")
        actionRes.triggered.connect(self.Model_to_HR)        


        actionDyn = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/dm.png")), "Dynamic Modeler")
        actionDyn.triggered.connect(self.ondynmButton)

        actiongd = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/guide.png")), "Surgical Guide")
        actiongd.triggered.connect(self.onsurgiguideButton)
        

        actiondt = self.osToolbar.addAction(qt.QIcon(self.resourcePath("Icons/dat.png")), "All Data")
        actiondt.triggered.connect(self.onalldataButton)


    def cleanup(self) -> None:
        """Called when the application closes and the module widget is destroyed."""
        self.removeObservers()

    def enter(self) -> None:
        """Called each time the user opens this module."""
        # Make sure parameter node exists and observed
        self.initializeParameterNode()

    def exit(self) -> None:
        """Called each time the user opens a different module."""
        # Do not react to parameter node changes (GUI will be updated when the user enters into the module)
        if self._parameterNode:
            self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            self._parameterNodeGuiTag = None
            

    def onSceneStartClose(self, caller, event) -> None:
        """Called just before the scene is closed."""
        # Parameter node will be reset, do not use it anymore
        self.setParameterNode(None)

    def onSceneEndClose(self, caller, event) -> None:
        """Called just after the scene is closed."""
        # If this module is shown while the scene is closed then recreate a new parameter node immediately
        if self.parent.isEntered:
            self.initializeParameterNode()

    def initializeParameterNode(self) -> None:
        """Ensure parameter node exists and observed."""
        # Parameter node stores all user choices in parameter values, node selections, etc.
        # so that when the scene is saved and reloaded, these settings are restored.

        self.setParameterNode(self.logic.getParameterNode())
        

    def setParameterNode(self, inputParameterNode: Optional[OralSurgModuleHomeParameterNode]) -> None:
        """
        Set and observe parameter node.
        Observation is needed because when the parameter node is changed then the GUI must be updated immediately.
        """

        if self._parameterNode:
            self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            self._parameterNode = inputParameterNode
        if self._parameterNode:
            # Note: in the .ui file, a Qt dynamic property called "SlicerParameterName" is set on each
            # ui element that needs connection.
            self._parameterNodeGuiTag = self._parameterNode.connectGui(self.ui)           
    

#
# OralSurgModuleHomeLogic
#


class OralSurgModuleHomeLogic(ScriptedLoadableModuleLogic):
    """This class should implement all the actual
    computation done by your module.  The interface
    should be such that other python code can import
    this class and make use of the functionality without
    requiring an instance of the Widget.
    Uses ScriptedLoadableModuleLogic base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self) -> None:
        """Called when the logic class is instantiated. Can be used for initializing member variables."""
        ScriptedLoadableModuleLogic.__init__(self)

    def getParameterNode(self):
        return OralSurgModuleHomeParameterNode(super().getParameterNode())


    def Volume_Deface_Layout(self):
        


        # Layout: 3D View (50%) και Sagittal (Yellow) View (50%) σε οριζόντια διάταξη
        customLayout = """
        <layout type="horizontal" split="true">
            <item size="1">
                <view class="vtkMRMLViewNode" singletontag="1">
                    <property name="viewlabel" action="default">3D</property>
                </view>
            </item>
            <item size="1">
                <view class="vtkMRMLSliceNode" singletontag="Yellow">
                    <property name="orientation" action="default">Sagittal</property>
                    <property name="viewlabel" action="default">Y</property>
                </view>
            </item>
        </layout>
        """

        # Εγγραφή του custom layout
        layoutManager = slicer.app.layoutManager()
        customLayoutId = random.randint(502, 5000)
        layoutManager.layoutLogic().GetLayoutNode().AddLayoutDescription(customLayoutId, customLayout)

        # Ενεργοποίηση του layout
        layoutManager.setLayout(customLayoutId)

        # --- 1. Αυτόματο Κεντράρισμα 3D Κάμερας ---
        # Παίρνουμε το widget του πρώτου 3D view (singletontag="1")
        threeDWidget = layoutManager.threeDWidget(0)
        if threeDWidget:
            threeDView = threeDWidget.threeDView()
            # Κεντράρισμα της κάμερας στα αντικείμενα της σκηνής
            threeDView.resetFocalPoint()

        # --- 2. Ρύθμιση του Sagittal (Yellow) View ---
        yellowSliceWidget = layoutManager.sliceWidget("Yellow")
        if yellowSliceWidget:
            yellowSliceWidget.sliceLogic().FitSliceToAll()

        # Σύνδεση του ενεργού volume με το Yellow slice
        currentVolume = slicer.util.getNode('vtkMRMLScalarVolumeNode*')
        
        if yellowSliceWidget and currentVolume:                
                yellowSliceLogic = yellowSliceWidget.sliceLogic()
                yellowSliceLogic.GetSliceCompositeNode().SetBackgroundVolumeID(currentVolume.GetID())
                yellowSliceLogic.FitSliceToAll()


 
#
# OralSurgModuleHomeTest
#


class OralSurgModuleHomeTest(ScriptedLoadableModuleTest):
    pass
 
