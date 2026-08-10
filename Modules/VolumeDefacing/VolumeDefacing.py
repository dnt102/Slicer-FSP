import logging
import os
from typing import Annotated, Optional
import ctk
import vtk
import slicer
from slicer.i18n import tr as _
from slicer.i18n import translate
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
from slicer.parameterNodeWrapper import (
    parameterNodeWrapper,
    WithinRange,
)
from slicer import vtkMRMLScalarVolumeNode
import numpy as np
from DICOMLib import DICOMExportScalarVolume
import qt
import random
import uuid
from datetime import datetime


#
# VolumeDefacing
#


class VolumeDefacing(ScriptedLoadableModule):
    """Uses ScriptedLoadableModule base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = _("Volume Defacing")  
        self.parent.categories = [translate("qSlicerAbstractCoreModule", "Examples")]
        self.parent.dependencies = []  
        self.parent.contributors = ["Dimitris Trikeriotis (Free Surgical Planner, Gnathion)"]          
        # _() function marks text as translatable to other languages
        self.parent.helpText = _("""
To deface CBCT volumes using two geometric methods: Curve-based defacing and Shell-based defacing.
See more information in <a href="https://github.com/organization/projectname#OralSurgModuleHome">module documentation</a>.
""")
       
        self.parent.acknowledgementText = _("""
This file was originally developed by Jean-Christophe Fillion-Robin, Kitware Inc., Andras Lasso, PerkLab,
and Steve Pieper, Isomics, Inc. and was partially funded by NIH grant 3P41RR013218-12S1.
""")


# VolumeDefacingParameterNode
#

@parameterNodeWrapper
class VolumeDefacingParameterNode:

    VolumeSelector: slicer.vtkMRMLScalarVolumeNode = None
    CurveSelector: slicer.vtkMRMLMarkupsCurveNode = None
    DefacedVolumeOutput: slicer.vtkMRMLScalarVolumeNode = None
    shellvolumeselector: slicer.vtkMRMLScalarVolumeNode = None
    ShellDefacedVolumeOutput: slicer.vtkMRMLScalarVolumeNode = None
    AnonVolumeSelector: slicer.vtkMRMLScalarVolumeNode = None
    
    
    RenderingSlider:Annotated[int, WithinRange(-800, 800)] = 0

    CheckPreserveOrigVol: bool = False

class VolumeDefacingGui:
    
    def __init__(self, ui):
        

        self.VolumeSelector = ui.VolumeSelector
        self.CurveSelector = ui.CurveSelector
        self.DefacedVolumeOutput = ui.DefacedVolumeOutput 
        self.shellvolumeselector = ui.shellvolumeselector 
        self.ShellDefacedVolumeOutput = ui.ShellDefacedVolumeOutput
        self.AnonVolumeSelector = ui.AnonVolumeSelector
        
    
        self.RenderingSlider = ui.RenderingSlider

        self.CheckPreserveOrigVol = ui.CheckPreserveOrigVol

#
# VolumeDefacingWidget
#


class VolumeDefacingWidget(ScriptedLoadableModuleWidget, VTKObservationMixin):
    """Uses ScriptedLoadableModuleWidget base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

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
        uiWidget = slicer.util.loadUI(self.resourcePath("UI/VolumeDefacing.ui"))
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
        self.logic = VolumeDefacingLogic()

        
        
        # These connections ensure that we update parameter node when scene is closed
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.StartCloseEvent, self.onSceneStartClose)
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.EndCloseEvent, self.onSceneEndClose)

        # Buttons # Connections

        self.ui.grbutton.connect('clicked(bool)', self.OnGreek)
        
        self.ui.engbutton.connect('clicked(bool)', self.OnEnglish) 
                                                   
        self.ui.DefaceButton.connect("clicked(bool)", self.CreateVolumeDefaced)

        self.ui.OrigVolDicomExprortButton.connect("clicked(bool)", self.ExportOriginalDICOM)        

        self.ui.DicomExprortButton.connect("clicked(bool)", self.ExportDefacedDICOM)

        self.ui.ShellDicomExprortButton.connect("clicked(bool)", self.ShellExportDefacedDICOM)

        self.ui.CurveDefacingCollapsibleButton.setProperty("collapsed", True)

        self.ui.ShellDefacingCollapsibleButton.setProperty("collapsed", True)

        self.ui.AnonymizeVolumeCollapsibleButton.setProperty("collapsed", True)        

        self.ui.CurveDefacingCollapsibleButton.setEnabled(False)

        self.ui.ShellDefacingCollapsibleButton.setEnabled(False) 
        
        self.ui.CheckPreserveOrigVol.stateChanged.connect(self.CloneOriginalVolume)

        self.ui.ShellCheckPreserveOrigVol.stateChanged.connect(self.ShellCloneOriginalVolume)

        self.ui.CurveSelector.nodeAdded.connect(self.NewCurvePoint)

        self.ui.VolumeSelector.connect('currentNodeChanged(vtkMRMLNode*)', self.Deface_Layout)

        self.ui.shellvolumeselector.connect('currentNodeChanged(vtkMRMLNode*)', self.Deface_Layout_Segment)

        self.ui.RenderingSlider.connect("valueChanged(int)",self.onRenderingSliderChanged)

        self.ui.ShellRenderingSlider.connect("valueChanged(int)",self.onShellRenderingSliderChanged)

        self.ui.NewDefaceButton.connect("clicked(bool)",self.NewDeface)

        self.ui.CurveRadioButton.toggled.connect(self.onCurveRadioButtonToggled)
        
        self.ui.ShellRadioButton.toggled.connect(self.onShellRadioButtonToggled)

        
       

        self.greek()
        self.english()


        # Make sure parameter node is initialized (needed for module reload)
        self.initializeParameterNode()


    def onCurveRadioButtonToggled(self, checked):
        
        if checked:
            self.ui.CurveDefacingCollapsibleButton.setEnabled(True)
            self.ui.CurveDefacingCollapsibleButton.setVisible(True)
            self.ui.ShellDefacingCollapsibleButton.setVisible(False)
            self.ui.CurveDefacingCollapsibleButton.setProperty("collapsed", False)

            

           

    def onShellRadioButtonToggled(self, checked):
        if checked:
            self.ui.ShellDefacingCollapsibleButton.setEnabled(True)
            self.ui.ShellDefacingCollapsibleButton.setVisible(True)
            self.ui.CurveDefacingCollapsibleButton.setVisible(False)
            self.ui.ShellDefacingCollapsibleButton.setProperty("collapsed", False)

  

    def greek(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "vdgr.png"))        
        self.ui.grbutton.setIcon(icon)
        
    def english(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "vdeng.png"))        
        self.ui.engbutton.setIcon(icon)


    def OnGreek(self):
                
        self.ui.AnonymizeVolumeCollapsibleButton.setText("Ανωνυμοποίηση Όγκου και Εξαγωγή Dicom")
        self.ui.label_10.setText("Εισαγωγή όγκου:")
        self.ui.OrigVolDicomExprortButton.setText("Ανωνυμοποίηση και Εξαγωγή")
        self.ui.CurveDefacingCollapsibleButton.setText("Διαδικασία Αποπροσωποποίησης με καμπύλη") 
        self.ui.label_2.setText("Εισαγωγή όγκου:")  
        self.ui.label_4.setText("Διατήρηση αρχικού όγκου: ") 
        self.ui.label.setText("Καμπύλη:")
        self.ui.label_5.setText("Εξαγωγή όγκου:")
        self.ui.DefaceButton.setText("Εφαρμογή Αποπροσωποποίησης")
        self.ui.label_3.setText("Ρύθμιση αδιαφάνειας όγκου: ") 
        self.ui.NewDefaceButton.setText("Εκκαθάριση")
        self.ui.ShellDefacingCollapsibleButton.setText("Διαδικασία Αποπροσωποποίησης με κέλυφος")
        self.ui.DicomExprortButton.setText("Εξαγωγή Dicom")
        self.ui.label_7.setText("Εισαγωγή όγκου:")  
        self.ui.label_6.setText("Διατήρηση αρχικού όγκου: ")
        self.ui.label_8.setText("Ρύθμιση αδιαφάνειας όγκου: ")
        self.ui.label_9.setText("Εξαγωγή όγκου:")
        self.ui.ShellDicomExprortButton.setText("Εξαγωγή Dicom")


    def OnEnglish(self):

        self.ui.AnonymizeVolumeCollapsibleButton.setText("Anonymize CBCT Volume and Dicom Export")
        self.ui.label_10.setText("Input Volume:")
        self.ui.OrigVolDicomExprortButton.setText("Anonymize and Export")        
        self.ui.CurveDefacingCollapsibleButton.setText("Curve-based Defacing Process")  
        self.ui.label_2.setText("Input Volume:")
        self.ui.label_4.setText("Original Volume Preserve: ") 
        self.ui.label.setText("Curve:")
        self.ui.label_5.setText("Output Volume:")  
        self.ui.DefaceButton.setText("Run Defacing") 
        self.ui.label_3.setText("Volume opacity tuning: ") 
        self.ui.NewDefaceButton.setText("Clear")       
        self.ui.ShellDefacingCollapsibleButton.setText("Shell-based Defacing Process")   
        self.ui.DicomExprortButton.setText("Dicom Export")
        self.ui.label_7.setText("Input Volume:")
        self.ui.label_6.setText("Original Volume Preserve: ")
        self.ui.label_8.setText("Volume opacity tuning: ")
        self.ui.label_9.setText("Output Volume:")
        self.ui.ShellDicomExprortButton.setText("Dicom Export")             


    def onShellRenderingSliderChanged(self, value):

        volumeNode = self.ui.shellvolumeselector.currentNode()
        if not volumeNode:
            return

        self.updateShellRendering(volumeNode, value)

    

    def updateShellRendering(self, volumeNode, shift):

        
        vrLogic = slicer.modules.volumerendering.logic()

        displayNode = vrLogic.GetFirstVolumeRenderingDisplayNode(volumeNode)

        opacity = displayNode.GetVolumePropertyNode().GetScalarOpacity()

        opacity.RemoveAllPoints()

        for p in self.originalOpacityPoints:

            opacity.AddPoint(
                p[0] + shift,
                p[1],
                p[2],
                p[3]
            )

        displayNode.GetVolumePropertyNode().Modified()


        


    def showShellVolumeRendering(self, currentVolume):

                

        vrLogic = slicer.modules.volumerendering.logic()

        # κλείσε όλα τα rendering
        vrNodes = slicer.util.getNodesByClass("vtkMRMLVolumeRenderingDisplayNode")

        for vr in vrNodes:
            vr.SetVisibility(False)

        displayNode = vrLogic.CreateDefaultVolumeRenderingNodes(currentVolume)

        preset = vrLogic.GetPresetByName("CT-Bone")

        displayNode.GetVolumePropertyNode().Copy(preset)

        self.originalOpacityPoints = []

        opacity = displayNode.GetVolumePropertyNode().GetScalarOpacity()

        for i in range(opacity.GetSize()):

            p = [0.0,0.0,0.0,0.0]
            opacity.GetNodeValue(i, p)

            self.originalOpacityPoints.append(p.copy())

        displayNode.SetVisibility(True)

        

    def widescreenLayout(self):
        slicer.app.layoutManager().setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutConventionalWidescreenView)        
        

    def Deface_Layout_Segment(self):

        self.widescreenLayout()

        currentVolume = self.ui.shellvolumeselector.currentNode()

        if currentVolume:
            self.showShellVolumeRendering(currentVolume)       

        

        # 1. Δημιουργία του Segmentation Node
        segmentationNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode", "Shell-based Defacing Segmentation")
        segmentationNode.CreateClosedSurfaceRepresentation()

        # 2. Δημιουργία ενός αυτόνομου Segment Editor Widget
        segmentEditorWidget = self.ui.DefacingSegmentEditorWidget


        # 3. Δημιουργία και σύνδεση του Parameter Node 
        segmentEditorNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentEditorNode")
        segmentEditorWidget.setMRMLSegmentEditorNode(segmentEditorNode)

        # 4. Σύνδεση του Segmentation Node με το Widget
        segmentEditorWidget.setSegmentationNode(segmentationNode)
        #currentVolume = self.ui.shellvolumeselector.currentNode()
        segmentEditorWidget.setSourceVolumeNode(currentVolume)#εδω θα μπει το volume απο το input / volumeselector

        # 5. Φιλτράρισμα των Effects
        allowedEffects = ["Surface cut", "Hollow", "Margin", "Mask volume"]
        segmentEditorWidget.setEffectNameOrder(allowedEffects)
        segmentEditorWidget.unorderedEffectsVisible = False
            

    def NewDeface(self):
        slicer.util.reloadScriptedModule("VolumeDefacing")
        
        self.ui.CurveDefacingCollapsibleButton.setVisible(True)
        self.ui.CurveDefacingCollapsibleButton.setEnabled(True)
        self.ui.CurveDefacingCollapsibleButton.setProperty("collapsed", False)
        

    def onRenderingSliderChanged(self, value):

        volumeNode = self.ui.VolumeSelector.currentNode()
        if not volumeNode:
            return

        self.logic.updateRendering(volumeNode, value)


    def Deface_Layout(self):  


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
        #currentVolume = slicer.util.getNode('vtkMRMLScalarVolumeNode*')
        currentVolume = self.ui.VolumeSelector.currentNode()

        if currentVolume:
            self.logic.showVolumeRendering(currentVolume)
        
        if yellowSliceWidget and currentVolume:
            yellowSliceLogic = yellowSliceWidget.sliceLogic()
            yellowSliceLogic.GetSliceCompositeNode().SetBackgroundVolumeID(currentVolume.GetID())
            yellowSliceLogic.FitSliceToAll()



    def NewCurvePoint(self, node=None):
        self.Deface_Layout()

        slicer.app.processEvents()
        
        placeModePersistence = 1
        slicer.modules.markups.logic().StartPlaceMode(placeModePersistence) 



    def CloneOriginalVolume(self, checkStatus):
                
        if checkStatus == qt.Qt.Checked:
            originalNode = self.ui.VolumeSelector.currentNode()
            clonedNode = slicer.modules.volumes.logic().CloneVolume(slicer.mrmlScene, originalNode, 'Volume Curve-Defaced') 
        else:
            print("Checkbox is unchecked")

    def ShellCloneOriginalVolume(self, checkStatus):
                
        if checkStatus == qt.Qt.Checked:
            originalNode = self.ui.shellvolumeselector.currentNode()
            clonedNode = slicer.modules.volumes.logic().CloneVolume(slicer.mrmlScene, originalNode, 'Volume Shell-Defaced') 
        else:
            print("Checkbox is unchecked")


    def CreateVolumeDefaced(self):

        volumeNode = self.ui.DefacedVolumeOutput.currentNode()

        curveNode = self.ui.CurveSelector.currentNode()

        if not volumeNode:
            slicer.util.errorDisplay("Select an output volume.")
            return

        if not curveNode:
            slicer.util.errorDisplay("Select a curve.")
            return

        self.logic.curveDefacing(volumeNode, curveNode)





    def ExportDefacedDICOM(self):

        import uuid
        from datetime import datetime

        # Επιλογή φακέλου εξαγωγής
        output_dicom_dir = qt.QFileDialog.getExistingDirectory(
            slicer.util.mainWindow(),
            "Select output folder"
        )

        if not output_dicom_dir:
            return

        # Τρέχον defaced volume
        volume_node = self.ui.DefacedVolumeOutput.currentNode()

        if not volume_node:
            slicer.util.errorDisplay("No defaced volume available.")
            return

        # ---------------------------------------------------------
        # Δημιουργία έγκυρων και μοναδικών anonymized identifiers
        # ---------------------------------------------------------

        now = datetime.now()

        date_value = now.strftime("%Y%m%d")
        time_value = now.strftime("%H%M%S")

        # Μοναδικό anonymized Patient ID
        patient_id = "ANON_" + uuid.uuid4().hex[:12].upper()

        # Έγκυρα DICOM UIDs
        study_uid = "2.25." + str(uuid.uuid4().int)
        series_uid = "2.25." + str(uuid.uuid4().int)
        frame_uid = "2.25." + str(uuid.uuid4().int)

        # ---------------------------------------------------------
        # DICOM tags
        # ---------------------------------------------------------

        tags = {
            'Patient Name': "Anonymous^Patient",
            'Patient ID': patient_id,
            'Patient Birth Date': "00010101",
            'Patient Sex': "O",
            'Patient Comments': "",

            'Study ID': "STUDY_001",
            'Study Date': date_value,
            'Study Time': time_value,
            'Study Description': "Defaced CBCT",

            'Series Number': "1",
            'Series Description': "Defaced_CBCT_Curved",

            'Modality': "CT",

            'Manufacturer': "Anonymous Manufacturer",
            'Model Name': "Anonymous Model",
            'Model': "Anonymous Model",
            'Institution Name': "Anonymous Institution",

            'Series Date': date_value,
            'Series Time': time_value,

            'Content Date': date_value,
            'Content Time': time_value,

            'Study Instance UID': study_uid,
            'Series Instance UID': series_uid,
            'Frame of Reference UID': frame_uid,
        }

        # ---------------------------------------------------------
        # Export
        # ---------------------------------------------------------

        print("Προετοιμασία εξαγωγής σε DICOM...")

        exporter = DICOMExportScalarVolume(
            study_uid,
            volume_node,
            tags,
            output_dicom_dir
        )

        print("Εγγραφή αρχείων DICOM... Παρακαλώ περιμένετε.")

        success = exporter.export()

        if success:
            slicer.util.infoDisplay(
                f"Επιτυχία! Τα DICOM αρχεία αποθηκεύτηκαν στο:\n{output_dicom_dir}"
            )
        else:
            slicer.util.errorDisplay(
                "Σφάλμα: Η δημιουργία των αρχείων DICOM απέτυχε."
            )





    def ExportOriginalDICOM(self):

        import uuid
        from datetime import datetime

        # Επιλογή φακέλου εξαγωγής
        output_dicom_dir = qt.QFileDialog.getExistingDirectory(
            slicer.util.mainWindow(),
            "Select output folder"
        )

        if not output_dicom_dir:
            return

        # Τρέχον original volume
        volume_node = self.ui.AnonVolumeSelector.currentNode()

        if not volume_node:
            slicer.util.errorDisplay("No original volume available.")
            return

        # ---------------------------------------------------------
        # Δημιουργία έγκυρων και μοναδικών anonymized identifiers
        # ---------------------------------------------------------

        now = datetime.now()

        date_value = now.strftime("%Y%m%d")
        time_value = now.strftime("%H%M%S")

        # Μοναδικό anonymized Patient ID
        patient_id = "ANON_" + uuid.uuid4().hex[:12].upper()

        # Έγκυρα DICOM UIDs
        study_uid = "2.25." + str(uuid.uuid4().int)
        series_uid = "2.25." + str(uuid.uuid4().int)
        frame_uid = "2.25." + str(uuid.uuid4().int)

        # ---------------------------------------------------------
        # DICOM tags
        # ---------------------------------------------------------

        tags = {
            'Patient Name': "Anonymous^Patient",
            'Patient ID': patient_id,
            'Patient Birth Date': "00010101",
            'Patient Sex': "O",
            'Patient Comments': "",

            'Study ID': "STUDY_001",
            'Study Date': date_value,
            'Study Time': time_value,
            'Study Description': "Anonymized CBCT",

            'Series Number': "1",
            'Series Description': "Original_CBCT_Anonymized",

            'Modality': "CT",

            'Manufacturer': "Anonymous Manufacturer",
            'Model Name': "Anonymous Model",
            'Model': "Anonymous Model",
            'Institution Name': "Anonymous Institution",

            'Series Date': date_value,
            'Series Time': time_value,

            'Content Date': date_value,
            'Content Time': time_value,

            'Study Instance UID': study_uid,
            'Series Instance UID': series_uid,
            'Frame of Reference UID': frame_uid,
        }

        # ---------------------------------------------------------
        # Export
        # ---------------------------------------------------------

        print("Προετοιμασία εξαγωγής σε DICOM...")

        exporter = DICOMExportScalarVolume(
            study_uid,
            volume_node,
            tags,
            output_dicom_dir
        )

        print("Εγγραφή αρχείων DICOM... Παρακαλώ περιμένετε.")

        success = exporter.export()

        if success:
            slicer.util.infoDisplay(
                f"Επιτυχία! Τα DICOM αρχεία αποθηκεύτηκαν στο:\n{output_dicom_dir}"
            )
        else:
            slicer.util.errorDisplay(
                "Σφάλμα: Η δημιουργία των αρχείων DICOM απέτυχε."
            )



    def ShellExportDefacedDICOM(self):
        
                                  

        import uuid
        from datetime import datetime

        # Επιλογή φακέλου εξαγωγής
        output_dicom_dir = qt.QFileDialog.getExistingDirectory(
            slicer.util.mainWindow(),
            "Select output folder"
        )

        if not output_dicom_dir:
            return

        # Τρέχον defaced volume
        volume_node = self.ui.ShellDefacedVolumeOutput.currentNode()

        if not volume_node:
            slicer.util.errorDisplay("No defaced volume available.")
            return

        # ---------------------------------------------------------
        # Δημιουργία έγκυρων και μοναδικών anonymized identifiers
        # ---------------------------------------------------------

        now = datetime.now()

        date_value = now.strftime("%Y%m%d")
        time_value = now.strftime("%H%M%S")

        # Μοναδικό anonymized Patient ID
        patient_id = "ANON_" + uuid.uuid4().hex[:12].upper()

        # Έγκυρα DICOM UIDs
        study_uid = "2.25." + str(uuid.uuid4().int)
        series_uid = "2.25." + str(uuid.uuid4().int)
        frame_uid = "2.25." + str(uuid.uuid4().int)

        # ---------------------------------------------------------
        # DICOM tags
        # ---------------------------------------------------------

        tags = {
            'Patient Name': "Anonymous^Patient",
            'Patient ID': patient_id,
            'Patient Birth Date': "00010101",
            'Patient Sex': "O",
            'Patient Comments': "",

            'Study ID': "STUDY_001",
            'Study Date': date_value,
            'Study Time': time_value,
            'Study Description': "Defaced CBCT",

            'Series Number': "1",
            'Series Description': "Defaced_CBCT_Curved",

            'Modality': "CT",

            'Manufacturer': "Anonymous Manufacturer",
            'Model Name': "Anonymous Model",
            'Model': "Anonymous Model",
            'Institution Name': "Anonymous Institution",

            'Series Date': date_value,
            'Series Time': time_value,

            'Content Date': date_value,
            'Content Time': time_value,

            'Study Instance UID': study_uid,
            'Series Instance UID': series_uid,
            'Frame of Reference UID': frame_uid,
        }

        # ---------------------------------------------------------
        # Export
        # ---------------------------------------------------------

        print("Προετοιμασία εξαγωγής σε DICOM...")

        exporter = DICOMExportScalarVolume(
            study_uid,
            volume_node,
            tags,
            output_dicom_dir
        )

        print("Εγγραφή αρχείων DICOM... Παρακαλώ περιμένετε.")

        success = exporter.export()

        if success:
            slicer.util.infoDisplay(
                f"Επιτυχία! Τα DICOM αρχεία αποθηκεύτηκαν στο:\n{output_dicom_dir}"
            )
        else:
            slicer.util.errorDisplay(
                "Σφάλμα: Η δημιουργία των αρχείων DICOM απέτυχε."
            )

    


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

        


            
    def setParameterNode(self, inputParameterNode: Optional[VolumeDefacingParameterNode]) -> None:
        if self._parameterNode:
            try:
                self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            except Exception:
                pass
            self._parameterNodeGuiTag = None

        self._parameterNode = inputParameterNode

        if self._parameterNode:
            guiWrapper = VolumeDefacingGui(self.ui)
            self._parameterNodeGuiTag = self._parameterNode.connectGui(guiWrapper)
    


#
# VolumeDefacingLogic
#


class VolumeDefacingLogic(ScriptedLoadableModuleLogic):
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
        return VolumeDefacingParameterNode(super().getParameterNode())

    def curveDefacing(self, volumeNode, curveNode):   


            #παίρνει τα points
            curve_points = curveNode.GetCurvePointsWorld()
            num_points = curve_points.GetNumberOfPoints()
            
            # Μετατροπή των σημείων της καμπύλης σε λίστα numpy για γρήγορο έλεγχο
            points_list = []
            for i in range(num_points):
                p = [0.0, 0.0, 0.0]
                curve_points.GetPoint(i, p)
                points_list.append(p)
            points_array = np.array(points_list) # Διάταξη: [X, Y, Z]
            
            # 3. Πρόσβαση στα Voxels της CBCT
            volume_array = slicer.util.arrayFromVolume(volumeNode)
            shape = volume_array.shape # Διάταξη στο Slicer Numpy: (Z, Y, X)
            
            # Λήψη του πίνακα μετασχηματισμού IJK σε RAS
            ijk_to_ras = vtk.vtkMatrix4x4()
            volumeNode.GetIJKToRASMatrix(ijk_to_ras)
            
            print("Υπολογισμός καμπυλόγραμμης κοπής... Παρακαλώ περιμένετε.")
            
            # 4. Σάρωση και Καμπυλόγραμμο Σβησίσιμο (Defacing)
            # Επειδή η καμπύλη σχεδιάστηκε στο Sagittal (Y-Z), ελέγχουμε για κάθε Z και Y 
            # αν το voxel βρίσκεται πιο μπροστά (Anterior) από το αντίστοιχο Y της καμπύλης.
            for z_idx in range(shape[0]):
                for y_idx in range(shape[1]):
                    # Μετατροπή του τρέχοντος voxel σε συντεταγμένες RAS (παίρνουμε ενδεικτικά το κέντρο του X)
                    coords_ijk = [int(shape[2]/2), y_idx, z_idx, 1]
                    coords_ras = ijk_to_ras.MultiplyPoint(coords_ijk)
                    voxel_y = coords_ras[1]
                    voxel_z = coords_ras[2]
                    
                    # Βρίσκουμε το σημείο της καμπύλης που βρίσκεται στο ίδιο ύψος (Z) με το voxel μας
                    # Ψάχνουμε το κοντινότερο Z στην ProfileCurve
                    z_distances = np.abs(points_array[:, 2] - voxel_z)
                    closest_point_idx = np.argmin(z_distances)
                    
                    # Αν το κοντινότερο σημείο της καμπύλης απέχει λιγότερο από 5mm σε ύψος (Z)
                    if z_distances[closest_point_idx] < 5.0:
                        curve_y = points_array[closest_point_idx, 1]
                        
                        # Στο Slicer (RAS), όσο πιο μπροστά (Anterior) πάμε, τόσο μεγαλώνει το Y.
                        # Αν το Y του voxel είναι μεγαλύτερο από το Y της καμπύλης, σημαίνει ότι 
                        # βρίσκεται "μπροστά" από το μαχαίρι (στη ζώνη του δέρματος/προσώπου).
                        if voxel_y > curve_y:
                            volume_array[z_idx, y_idx, :] = -1000 # Σβήσιμο όλης της σειράς X (αέρας)
                            
            # 5. Ανανέωση του Slicer για να εμφανιστεί το αποτέλεσμα
            slicer.util.arrayFromVolumeModified(volumeNode)

            self.showVolumeRendering(volumeNode)
            self.updateRendering(volumeNode, -700)
            
            slicer.util.infoDisplay("Το καμπυλόγραμμο Defacing ολοκληρώθηκε επιτυχώς! Ο βλεννογόνος προστατεύτηκε.")

            



    def updateRendering(self, volumeNode, shift):
        

        
        vrLogic = slicer.modules.volumerendering.logic()

        displayNode = vrLogic.GetFirstVolumeRenderingDisplayNode(volumeNode)

        opacity = displayNode.GetVolumePropertyNode().GetScalarOpacity()

        opacity.RemoveAllPoints()

        for p in self.originalOpacityPoints:

            opacity.AddPoint(
                p[0] + shift,
                p[1],
                p[2],
                p[3]
            )

        displayNode.GetVolumePropertyNode().Modified()


        


    def showVolumeRendering(self, currentVolume):

        vrLogic = slicer.modules.volumerendering.logic()

        # κλείσε όλα τα rendering
        vrNodes = slicer.util.getNodesByClass("vtkMRMLVolumeRenderingDisplayNode")

        for vr in vrNodes:
            vr.SetVisibility(False)

        displayNode = vrLogic.CreateDefaultVolumeRenderingNodes(currentVolume)

        preset = vrLogic.GetPresetByName("CT-Bone")

        displayNode.GetVolumePropertyNode().Copy(preset)

        self.originalOpacityPoints = []

        opacity = displayNode.GetVolumePropertyNode().GetScalarOpacity()

        for i in range(opacity.GetSize()):

            p = [0.0,0.0,0.0,0.0]
            opacity.GetNodeValue(i, p)

            self.originalOpacityPoints.append(p.copy())

        displayNode.SetVisibility(True)



    


# VolumeDefacingTest
#


class VolumeDefacingTest(ScriptedLoadableModuleTest):
        
    pass



        
