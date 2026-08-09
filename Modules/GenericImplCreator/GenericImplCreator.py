import logging
import os, sys
resourcesPath = os.path.join(os.path.dirname(__file__), "Resources")
if resourcesPath not in sys.path:
    sys.path.append(resourcesPath)

##import MIS7XD_libUp
##import MIS7XD_libLow
##import MIS7XD_lib
import glob
import json
from typing import Annotated, Optional
import qt
import vtk
import ctk
import re
import math
import csv
import slicer
from slicer.i18n import tr as _
from slicer.i18n import translate
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
from slicer.parameterNodeWrapper import (
    parameterNodeWrapper,
    WithinRange,
)
import ModelRegistration
import random
import numpy as np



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

def greek_to_latin_transliterate(text):
    return ''.join(greek_to_latin.get(ch, ch) for ch in text)



class GenericImplCreator(ScriptedLoadableModule):
    """Uses ScriptedLoadableModule base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = _("Generic Implant Creator")  
        
        self.parent.categories = [translate("qSlicerAbstractCoreModule", "Examples")]
        self.parent.dependencies = []  
        self.parent.contributors = ["Dimitris Trikeriotis (Gnathion)"]          
        
        self.parent.helpText = _("""
First to generate pre-implant models, then to align with virtual implants(built-in library), positioned prosthetically-driven.
See more information in <a href="https://github.com/organization/projectname#GenericImplCreator">module documentation</a>.
""")
        self.parent.acknowledgementText = _("""
This file was originally developed by Jean-Christophe Fillion-Robin, Kitware Inc., Andras Lasso, PerkLab,
and Steve Pieper, Isomics, Inc. and was partially funded by NIH grant 3P41RR013218-12S1.
""")


#
# GenericImplCreatorParameterNode
#
'''
The parameters needed by the module.
RegisteSubjectHierarchyTreeView and MarkupsToModelNode were commented out
because of the error: "Unable to create serializer for {classtype} member {name}")
probably due to the fact that no GUI connector is yet available. Fix????
'''


@parameterNodeWrapper
class GenericImplCreatorParameterNode:
    # Simple parameters
    selectjawcomboBox: str = "None"
    selectbrandcomboBox: str = "None"
    selectimplantsystemcomboBox: str = "None"
    selectimplantcomboBox: str = "None"
    locationcomboBox: str = "None"
    plainpointListComboBox:str = "None"

    newBrandNameLineEdit:str = "None"
    newSystemNameLineEdit:str = "None"
    newSizeLineEdit:str = "None"


    # UI numeric/bool settings
    tubeRadiusSpinbox: Annotated[float, WithinRange(0.0, 10.0)] = 0.0
    tubeSidesSpinBox:  Annotated[int,   WithinRange(3, 200)]     = 20
    tubeCappingCheckBox: bool = True
    pointDistanceSpinBox: Annotated[float, WithinRange(0.0, 100.0)] = 0.0

    dTopSpinBox: Annotated[float, WithinRange(0.0, 99.9)] = 0.0
    dBaseSpinBox: Annotated[float, WithinRange(0.0, 99.9)] = 0.0
    lengthSpinBox: Annotated[float, WithinRange(0.0, 99.9)] = 0.0
    ringODSpinBox: Annotated[float, WithinRange(0.0, 99.9)] = 8.4
    ringIDSpinBox: Annotated[float, WithinRange(0.0, 99.9)] = 4.8
    ringHeightSpinBox: Annotated[float, WithinRange(0.0, 99.9)] = 6.0
    offsetSpinBox: Annotated[float, WithinRange(0.0, 99.9)] = 0.0


    # Node selections
    pointListComboBox: slicer.vtkMRMLMarkupsFiducialNode = None
    
    #markupsToModelComboBox: slicer.vtkMRMLMarkupsToModelNode = None
    #ImplantSubjectHierarchyTreeView:slicer.qMRMLSubjectHierarchyTreeViewNode
    #RestSubjectHierarchyTreeView:slicer.qMRMLSubjectHierarchyTreeViewNode

'''
Because of the error:AttributeError: 'dict' object has no attribute '__dict__'
instead of passing a dictionary directly to connectGui()
an object/class (self.ui) is used, that contains all the named widgets.
'''  

class GenericImplCreatorGui:
    def __init__(self, ui):
        
        self.selectjawcomboBox = ui.selectjawcomboBox
        self.selectbrandcomboBox = ui.selectbrandcomboBox      
        selectimplantsystemcomboBox = ui.selectimplantsystemcomboBox
        self.selectimplantcomboBox = ui.selectimplantcomboBox
        self.locationcomboBox = ui.locationcomboBox
        self.plainpointListComboBox=ui.plainpointListComboBox

        self.newBrandNameLineEdit = ui.newBrandNameLineEdit
        self.newSystemNameLineEdit = ui.newSystemNameLineEdit
        self.newSizeLineEdit = ui.newSizeLineEdit
        
        
        self.tubeRadiusSpinbox = ui.tubeRadiusSpinbox
        self.tubeSidesSpinBox = ui.tubeSidesSpinBox
        self.tubeCappingCheckBox = ui.tubeCappingCheckBox
        self.pointDistanceSpinBox = ui.pointDistanceSpinBox


        self.dTopSpinBox= ui.dTopSpinBox
        self.dBaseSpinBox= ui.dBaseSpinBox
        self.lengthSpinBox= ui.lengthSpinBox 
        self.ringIDSpinBox= ui.ringIDSpinBox
        self.ringHeightSpinBox= ui.ringHeightSpinBox
        self.offsetSpinBox= ui.offsetSpinBox

        
        self.pointListComboBox = ui.pointListComboBox
        #self.markupsToModelComboBox = ui.markupsToModelComboBox
        #self.ImplantSubjectHierarchyTreeView = ui.ImplantSubjectHierarchyTreeView
        #self.RestSubjectHierarchyTreeView= ui.RestSubjectHierarchyTreeView

#
# GenericImplCreatorWidget
#


class GenericImplCreatorWidget(ScriptedLoadableModuleWidget, VTKObservationMixin):


    
    """Uses ScriptedLoadableModuleWidget base class, available at:

    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """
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
        
        # Κρατάμε το tag του observer για να μπορούμε να τον αφαιρέσουμε μετά
        self.observedPointListNode = None  # Κρατάει το node που παρακολουθούμε
        self.pointListObserverTag = None   # Κρατάει το ID του observer

    def setup(self) -> None:
        """Called when the user opens the module the first time and the widget is initialized."""
        ScriptedLoadableModuleWidget.setup(self)

        # Load widget from .ui file (created by Qt Designer).
        # Additional widgets can be instantiated manually and added to self.layout.
        uiWidget = slicer.util.loadUI(self.resourcePath("UI/GenericImplCreator.ui"))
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
        self.logic = GenericImplCreatorLogic()

        # Connections

        # These connections ensure that we update parameter node when scene is closed
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.StartCloseEvent, self.onSceneStartClose)
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.EndCloseEvent, self.onSceneEndClose)
       

        # Other connections, buttons , functions       
        
                
        self.ui.preimplant_applyButton.clicked.connect(self.onApply)
        self.ui.modifypointsButton.clicked.connect(self.onmodifypoints)
        
        self.ui.grbutton.connect('clicked(bool)', self.OnGreek)
        self.ui.engbutton.connect('clicked(bool)', self.OnEnglish)
 
        self.greek()
        self.english()  

        self.FilterTreeItems()
        self.FilterTreeItems_2()

        self.ui.generateimplant.connect("clicked(bool)", self.createGenericImplant)



        
        self.ui.exportlocButton.connect("clicked(bool)", self.onredexport)
        self.ui.importlocButton.connect("clicked(bool)", self.onredreset)
        self.ui.exportimplButton.connect("clicked(bool)",self.implant_coords_exp)
        self.ui.importimplButton.connect("clicked(bool)",self.implant_coords_imp)

        self.ui.implantstreeButton.connect("clicked(bool)", self.onimplantstreeButton)
        self.ui.modelpoint2Button.connect("clicked(bool)", self.onmodelpoint2Button)

        self.ui.delimpl.connect("clicked(bool)", self.cleanupImplant)        

        self.retrievepatient()
        
        self.ui.pointListComboBox.nodeAdded.connect(self.onnewpoint)

        
        self.ui.plainpointListComboBox.currentTextChanged.connect(self.syncPlainToNodeCombo)        
        
        self.ui.markupsToModelComboBox.currentNodeChanged.connect(self.onMarkupsToModelNodeChanged)
        self.ui.markupsToModelComboBox.nodeAdded.connect(self.onNodAdd)
        self.currentMarkupsToModelNode = None
        self.updateUI() 

        self.ui.patientnamelabel.hide()
        self.ui.label_14.hide()
        self.ui.tubeSidesSpinBox.hide()
        self.ui.label_13.hide()
        self.ui.tubeCappingCheckBox.hide()

        self.ui.pointListComboBox.hide()
        
        self.populate_locationList()
        self.populate_jaw_List()
        self.populate_Point_List()        
        self.getAvailableSystems()        
        self.refreshBrands()

       
        availableFiles = self.getAvailableSystems() 

        allBrands = set()
        for fileName in availableFiles:
            data = self.loadLibraryData(fileName)
            if data and "Brand" in data:
                allBrands.add(data["Brand"])

        
        self.ui.selectbrandcomboBox.clear()
        if allBrands:
            self.ui.selectbrandcomboBox.addItems(sorted(list(allBrands)))


        self.ui.saveNewImplantButton.connect("clicked(bool)", self.onSaveNewImplant)

        # 3. Σύνδεση Events
        
        self.ui.selectbrandcomboBox.connect('currentIndexChanged(int)', self.updateSystems)
        self.ui.selectbrandcomboBox.currentIndexChanged.connect(self.updateSystems)
        self.ui.selectimplantsystemcomboBox.currentIndexChanged.connect(self.updateImplantSizes)
        self.ui.selectimplantcomboBox.currentIndexChanged.connect(self.updateImplantSizes)        
        self.ui.pointListComboBox.connect("currentNodeChanged(vtkMRMLNode*)", self.onPointListChanged)
        
        
        self.initializeParameterNode()


    def refreshBrands(self):
        """Διαβάζει όλα τα JSON και γεμίζει το πρώτο ComboBox (Brands)"""
        availableFiles = self.getAvailableSystems()
        allBrands = set()
        
        for fileName in availableFiles:
            data = self.loadLibraryData(fileName)
            if data and "Brand" in data:
                allBrands.add(data["Brand"])
        
        self.ui.selectbrandcomboBox.blockSignals(True)
        self.ui.selectbrandcomboBox.clear()
        if allBrands:
            self.ui.selectbrandcomboBox.addItems(sorted(list(allBrands)))
        else:
            self.ui.selectbrandcomboBox.addItem("None Found")
        self.ui.selectbrandcomboBox.blockSignals(False)
        
        
        self.updateSystems()

            
        
    def getAvailableSystems(self):
        """Επιστρέφει μια λίστα με τα ονόματα των διαθέσιμων JSON αρχείων"""
        libPath = self.resourcePath("Libraries")
        if not os.path.exists(libPath):
            os.makedirs(libPath)
            
        # Παίρνει όλα τα .json αρχεία
        files = glob.glob(os.path.join(libPath, "*.json"))
        # Επιστρέφει μόνο τα ονόματα (π.χ. "MIS_Seven") χωρίς το .json
        print([os.path.splitext(os.path.basename(f))[0] for f in files])
        return [os.path.splitext(os.path.basename(f))[0] for f in files]

    def loadLibraryData(self, fileName):
        filePath = os.path.join(self.resourcePath("Libraries"), f"{fileName}.json")
        try:
            with open(filePath, 'r', encoding='utf-8') as f:
                full_data = json.load(f)
                return full_data 
        except Exception as e:
            print(f"Error: {e}")
            return None    


    def onSaveNewImplant(self):
        brandName = self.ui.newBrandNameLineEdit.text
        systemName = self.ui.newSystemNameLineEdit.text
        sizeName = self.ui.newSizeLineEdit.text
        
        # 1. Φόρτωση υπαρχόντων δεδομένων ή δημιουργία νέου σκελετού
        currentFileContent = self.loadLibraryData(systemName)
        
        if not currentFileContent: # Αν το αρχείο δεν υπάρχει
            currentFileContent = {
                "Brand": brandName,
                "System": systemName,
                "Sizes": {}
            }
        
        # 2. Προσθήκη/Ενημέρωση του μεγέθους μέσα στο "Sizes"
        currentFileContent["Sizes"][sizeName] = {
            "D_top": self.ui.dTopSpinBox.value,
            "D_base": self.ui.dBaseSpinBox.value,
            "L": self.ui.lengthSpinBox.value,
            "Offset": self.ui.offsetSpinBox.value,
            "Ring_OD": self.ui.ringODSpinBox.value,  
            "Ring_ID": self.ui.ringIDSpinBox.value,  
            "Ring_H": self.ui.ringHeightSpinBox.value 
        }
        
        # 3. Αποθήκευση
        libPath = self.resourcePath("Libraries")
        safe_name = systemName.replace("/", "_").replace("\\", "_")
        filePath = os.path.join(libPath, f"{safe_name}.json")
        
        with open(filePath, 'w', encoding='utf-8') as f:
            json.dump(currentFileContent, f, indent=4)
            
        slicer.util.infoDisplay("Η βιβλιοθήκη ενημερώθηκε!")
        self.refreshBrands()
    

    def updateSystems(self):
        selectedBrand = self.ui.selectbrandcomboBox.currentText
        if not selectedBrand:
            return
        availableFiles = self.getAvailableSystems()
        
        systemsForThisBrand = []
        for fileName in availableFiles:
            data = self.loadLibraryData(fileName)
            if data and data.get("Brand") == selectedBrand:
                # Χρησιμοποιούμε το όνομα του αρχείου ή το εσωτερικό "System" name
                systemsForThisBrand.append(data.get("System", fileName))
                
        self.ui.selectimplantsystemcomboBox.blockSignals(True) 
        self.ui.selectimplantsystemcomboBox.clear()
        self.ui.selectimplantsystemcomboBox.addItems(systemsForThisBrand)
        self.ui.selectimplantsystemcomboBox.blockSignals(False)
        
        self.updateImplantSizes()
        

    def updateImplantSizes(self):
        systemName = self.ui.selectimplantsystemcomboBox.currentText
        if not systemName:
            return
            
        fullData = self.loadLibraryData(systemName)
        if fullData and "Sizes" in fullData:
            self.currentData = fullData["Sizes"]            
            
            if self.ui.selectimplantcomboBox.count == 0 or \
               self.ui.selectimplantcomboBox.itemText(0) not in self.currentData:
                self.ui.selectimplantcomboBox.blockSignals(True)
                self.ui.selectimplantcomboBox.clear()
                self.ui.selectimplantcomboBox.addItems(list(self.currentData.keys()))
                self.ui.selectimplantcomboBox.blockSignals(False)

            selected_implant = self.ui.selectimplantcomboBox.currentText
            spec = self.currentData.get(selected_implant)
            
            if spec:
                # Ενημέρωση των SpinBoxes (Auto-population)
                self.ui.dTopSpinBox.setValue(float(spec.get('D_top', 0.0)))
                self.ui.dBaseSpinBox.setValue(float(spec.get('D_base', 0.0)))
                self.ui.lengthSpinBox.setValue(float(spec.get('L', 0.0)))
                self.ui.offsetSpinBox.setValue(float(spec.get('Offset', 0.0)))
                
                # Ring SpinBoxes
                self.ui.ringODSpinBox.setValue(float(spec.get('Ring_OD', 8.4)))
                self.ui.ringIDSpinBox.setValue(float(spec.get('Ring_ID', 4.8)))
                self.ui.ringHeightSpinBox.setValue(float(spec.get('Ring_H', 6.0)))


    def onimplantstreeButton(self):
        self.FilterTreeItems()


    def onmodelpoint2Button(self):
        self.FilterTreeItems_2()




    def populate_Point_List(self):                    

        Point_list= ['None',
                '#18p', '#17p', '#16p', '#15p', '#14p','#13p','#12p','#11p',
                '#21p', '#22p', '#23p', '#24p', '#25p','#26p','#27p','#28p',
                '#38p', '#37p', '#36p', '#35p', '#34p','#33p','#32p','#31p',
                '#41p', '#42p', '#43p', '#44p', '#45p','#46p','#47p','#48p',
                '#RPTp', 'LPTp', 'RZG1p', 'LZG1p','RZG2p','LZG2p' 
                ]       
        for point in Point_list:
            self.ui.plainpointListComboBox.addItem(point)


    def populate_locationList(self):

        location_list= ['None',                        
                        '#18', '#17', '#16', '#15', '#14', '#13','#12','#11',
                        '#21', '#22', '#23', '#24', '#25','#26','#27','#28',
                        '#38', '#37', '#36', '#35', '#34', '#33','#32','#31',
                        '#41', '#42', '#43', '#44', '#45','#46','#47','#48',
                        'L#1','L#2','L#3','L#4','L#5','L#6','L#7','L#8',
                        'L#9','L#10','L#11','L#12','L#13','L#14','L#15','L#16',
                        'L#17','L#18','L#19','L#20','L#21','L#22','L#23','L#24',
                        'L#25','L#26','L#27','L#28','L#29','L#30','L#31','L#32'
                        ]                                             
                                        
                  
        for loc in location_list:
            self.ui.locationcomboBox.addItem(loc)
             


    def populate_jaw_List(self):
        self.ui.selectjawcomboBox.clear()
        self.ui.selectjawcomboBox.addItems(['None', 'Upper', 'Lower'])



    def greek(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "gigr.png"))        
        self.ui.grbutton.setIcon(icon)

    def english(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "gieng.png"))        
        self.ui.engbutton.setIcon(icon)            

    def OnGreek(self):
        
        self.ui.genCollapsibleButton.setText("Δημιουργία προσχεδίου και εικονικού εμφυτεύματος")  
        self.ui.label_13.setText("Πώμα")        
        self.ui.label_14.setText("Πλευρές")        
        self.ui.label_17.setText("Προσθήκη/Επιλογή Εμφυτεύματος:")        
        self.ui.label_16.setText("Σημεία:")        
        self.ui.label_15.setText("Ακτίνα:")        
        self.ui.label_12.setText("Μήκος:")
        self.ui.label_10.setText("Θέση:")
        self.ui.label_22.setText("Απόσταση από ΚΦΝ:") 
        self.ui.exportlocButton.setText("Εξαγωγή Τομής")        
        self.ui.importlocButton.setText("Εισαγωγή Τομής")
        self.ui.exportimplButton.setText("Εξαγωγή Εμφυτεύματος")
        self.ui.importimplButton.setText("Εισαγωγή Εμφυτεύματος")        
        self.ui.modifypointsButton.setText("Τροποποίηση Προσχεδίου")        
        self.ui.preimplant_applyButton.setText("Ολοκλήρωση Προσχεδίου")        
        self.ui.label_7.setText("Επιλογή γνάθου:")        
        self.ui.label_6.setText("Εμπορικό όνομα:")        
        self.ui.label_9.setText("Εμφυτευματκό Σύστημα:")        
        self.ui.label_8.setText("Μοντέλο Εμφυτεύματος:")        
        self.ui.generateimplant.setText("Δημιουργία Εμφυτεύματος")
        self.ui.delimpl.setText("Διαγραφή Εμφυτεύματος")
        


    def OnEnglish(self):
        
        self.ui.genCollapsibleButton.setText("Create preimplant and generic implant unit")  
        self.ui.label_13.setText("cap")        
        self.ui.label_14.setText("Sides")        
        self.ui.label_17.setText("Add/Select Implant:")        
        self.ui.label_16.setText("Points:")        
        self.ui.label_14.setText("Radius:")        
        self.ui.label_12.setText("Length:")
        self.ui.label_10.setText("Location:")
        self.ui.label_22.setText("Distance from MC:") 
        self.ui.exportlocButton.setText("Export Slice")        
        self.ui.importlocButton.setText("Import Slice")
        self.ui.exportimplButton.setText("Export Implant")
        self.ui.importimplButton.setText("Import Implant")        
        self.ui.modifypointsButton.setText("Modify Pre_Implant")        
        self.ui.preimplant_applyButton.setText("Create Pre_implant")        
        self.ui.label_7.setText("Select Jaw:")        
        self.ui.label_6.setText("Brand Name:")        
        self.ui.label_9.setText("Implant System:")        
        self.ui.label_8.setText("Implant Model:")        
        self.ui.generateimplant.setText("Create Implant")
        self.ui.delimpl.setText("Delete Implant")       





    def syncPlainToNodeCombo(self, selectedText):
        if not selectedText or selectedText == "None":
            self.ui.pointListComboBox.setCurrentNode(None)
            return

        # 1. ΑΣΦΑΛΗΣ ΑΝΑΖΗΤΗΣΗ (Δεν πετάει error αν δεν το βρει)
        node = slicer.mrmlScene.GetFirstNodeByName(selectedText)
        
        # 2. ΑΝ ΔΕΝ ΥΠΑΡΧΕΙ, ΤΟ ΔΗΜΙΟΥΡΓΟΥΜΕ ΤΩΡΑ
        if not node:
            print(f"Node {selectedText} not found. Creating new one...")
            node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode", selectedText)
            node.CreateDefaultDisplayNodes()
            node.GetDisplayNode().SetSelectedColor(0, 1, 0) # Πράσινο χρώμα

        # 3. ΕΝΗΜΕΡΩΣΗ ΤΟΥ ΚΡΥΦΟΥ NODE COMBOBOX
        # Εφόσον πλέον το node σίγουρα υπάρχει (είτε βρέθηκε είτε δημιουργήθηκε),
        # το περνάμε στο παλιό widget.
        self.ui.pointListComboBox.setCurrentNode(node)
        
        # 4. ΕΝΕΡΓΟΠΟΙΗΣΗ ΤΟΥ PLACE MODE
        selectionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLSelectionNodeCombination")
        if selectionNode:
            selectionNode.SetReferenceActivePlaceNodeClassName("vtkMRMLMarkupsFiducialNode")
            selectionNode.SetActivePlaceNodeID(node.GetID())
            
        slicer.modules.markups.logic().StartPlaceMode(1)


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
            return

        patientName = (patient_itemList[0])[:20]

        # Μετατροπή ελληνικών χαρακτήρων σε λατινικούς
        latinPatientName = greek_to_latin_transliterate(patientName)

        # Sanitize patient name for filesystem
        safePatientName = re.sub(r'[^A-Za-z0-9_\- ]+', '_', latinPatientName).strip()
        print("Sanitized patient name:", safePatientName)

        # Update label in UI
        self.ui.patientnamelabel.setText(safePatientName)

        # Base directories
        slicer_base = slicer.app.slicerHome
        path = os.path.join(slicer_base, "red_slice", safePatientName)
        if not os.path.exists(path):
            os.makedirs(path)
        else:
            print("The new directory:", path, "already exists and so it is not created!")

        # Retrieve Volume Info
        volumeNode = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLScalarVolumeNode")
        if not volumeNode:
            slicer.util.errorDisplay("Δεν υπάρχει CT για τον ασθενή! - No volume loaded for this patient!")
            return

        imageData = volumeNode.GetImageData()
        if not imageData:
            slicer.util.errorDisplay("Δεν υπάρχουν εικόνες στην εξέταση! - Volume has no image data!")
            return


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
                 
            
    def onredexport(self) -> None:
               

        def get_slice_plane_coordinates(sliceNode):
            # Get the 4x4 slice to RAS transform matrix
            sliceToRAS = sliceNode.GetSliceToRAS()
            slicePlaneCoordinates = []

            # Extract the origin and axis vectors
            origin = [0, 0, 0, 1]
            xAxis = [1, 0, 0, 0]
            yAxis = [0, 1, 0, 0]
            zAxis = [0, 0, 1, 0]

            originRAS = sliceToRAS.MultiplyPoint(origin)
            xAxisRAS = sliceToRAS.MultiplyPoint(xAxis)
            yAxisRAS = sliceToRAS.MultiplyPoint(yAxis)
            zAxisRAS = sliceToRAS.MultiplyPoint(zAxis)

            slicePlaneCoordinates.append([originRAS[0], originRAS[1], originRAS[2]])
            slicePlaneCoordinates.append([ xAxisRAS[0], xAxisRAS[1], xAxisRAS[2]])
            slicePlaneCoordinates.append([ yAxisRAS[0], yAxisRAS[1], yAxisRAS[2]])
            slicePlaneCoordinates.append([ zAxisRAS[0], zAxisRAS[1], zAxisRAS[2]])

            return slicePlaneCoordinates

        def save_coordinates_to_csv(coordinates, filename):
            with open(filename, mode='w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(["Point", "X", "Y", "Z"])
                writer.writerows(coordinates)

        sliceNode_Red = slicer.mrmlScene.GetNodeByID('vtkMRMLSliceNodeRed')



        if sliceNode_Red:
            coordinates = get_slice_plane_coordinates(sliceNode_Red)

            slicer_base = slicer.app.slicerHome  
            path = os.path.join(slicer_base, "red_slice", self.ui.patientnamelabel.text)
            isExist = os.path.exists(path)
            if not isExist:
                os.makedirs(path)
                print("The new directory:", path, "is created!")
            else:
                print("The new directory:", path, "is not created!")
                exit
                          
           
            location=self.ui.locationcomboBox.currentText    
            
            file_name = path + '/' + location +'.csv'
            save_coordinates_to_csv(coordinates, file_name)
            print('red_Coordinates:',file_name)
              

    def onredreset(self) -> None:

        slicer_base = slicer.app.slicerHome        
        slice_dir = os.path.join(slicer_base, "red_slice", self.ui.patientnamelabel.text)
        coordinates_list = os.listdir(slice_dir)      
        
        location2=self.ui.locationcomboBox.currentText
        filename=slice_dir +'/' +  location2 +'.csv'
        
        with open(filename, mode='r', newline='') as file:
            reader = csv.reader(file)
            csv_list=[]
            for line in reader:
                csv_list.append(line)
            print(csv_list[1])
            print(csv_list[4])

        position_coord= list(map(float, csv_list[1]))
        print(position_coord)
        normal_coord = list(map(float, csv_list[4]))
        print(normal_coord)        

            
        def setSlicePoseFromSliceNormalAndPosition(sliceNode, sliceNormal, slicePosition, defaultViewUpDirection=None, backupViewRightDirection=None):
          
          # Fix up input directions
          if defaultViewUpDirection is None:
            defaultViewUpDirection = [0,0,1]
          if backupViewRightDirection is None:
            backupViewRightDirection = [-1,0,0]
          if sliceNormal[1]>=0:
            sliceNormalStandardized = sliceNormal
          else:
            sliceNormalStandardized = [-sliceNormal[0], -sliceNormal[1], -sliceNormal[2]]
          # Compute slice axes
          sliceNormalViewUpAngle = vtk.vtkMath.AngleBetweenVectors(sliceNormalStandardized, defaultViewUpDirection)
          angleTooSmallThresholdRad = 0.25 # about 15 degrees
          if sliceNormalViewUpAngle > angleTooSmallThresholdRad and sliceNormalViewUpAngle < vtk.vtkMath.Pi() - angleTooSmallThresholdRad:
            viewUpDirection = defaultViewUpDirection
            sliceAxisY = viewUpDirection
            sliceAxisX = [0, 0, 0]
            vtk.vtkMath.Cross(sliceAxisY, sliceNormalStandardized, sliceAxisX)
          else:
            sliceAxisX = backupViewRightDirection
          # Set slice axes
          sliceNode.SetSliceToRASByNTP(sliceNormalStandardized[0], sliceNormalStandardized[1], sliceNormalStandardized[2],
            sliceAxisX[0], sliceAxisX[1], sliceAxisX[2],
            slicePosition[0], slicePosition[1], slicePosition[2], 0)

          # Example usage:
        sliceNode = slicer.util.getNode("vtkMRMLSliceNodeRed")
        transformNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLTransformNode")
        transformNode.SetDisplayVisibility(False) 
        transformNode.SetName("slicetransform_red")
        transformNode= slicer.util.getNode("slicetransform_red")

        transformMatrix = vtk.vtkMatrix4x4()
        transformNode.GetMatrixTransformToParent(transformMatrix)
          
        sliceNormal = normal_coord
        slicePosition = position_coord

        setSlicePoseFromSliceNormalAndPosition(sliceNode, sliceNormal, slicePosition)




    def cleanupImplant(self):

        # Παίρνουμε όλα τα nodes της σκηνής
        all_nodes = slicer.mrmlScene.GetNodes()

        # Λίστα για να αποθηκεύσουμε προσωρινά τα nodes προς διαγραφή 
        # (για να μη χαλάσει το indexing του loop καθώς σβήνουμε)
        nodes_to_remove = []
        keyword=self.ui.locationcomboBox.currentText

        for i in range(all_nodes.GetNumberOfItems()):
            node = all_nodes.GetItemAsObject(i)
            # Ελέγχουμε αν το όνομα ξεκινάει με το keyword            
            if node.GetName().startswith(keyword):
                nodes_to_remove.append(node)

        # Διαγραφή των nodes που βρέθηκαν        
        
        for node in nodes_to_remove:
            slicer.mrmlScene.RemoveNode(node)
        
        self.ui.plainpointListComboBox.setCurrentText('None')
        print(f"Διαγράφηκαν {len(nodes_to_remove)} nodes.")


##    def cleanupImplant(self):
##        keyword = self.ui.locationcomboBox.currentText # π.χ. "11"
##        all_nodes = slicer.mrmlScene.GetNodesByClass("vtkMRMLNode")
##        nodes_to_remove = []
##
##        for i in range(all_nodes.GetNumberOfItems()):
##            node = all_nodes.GetItemAsObject(i)
##            # Ελέγχουμε αν έχει ΤΑΥΤΟΧΡΟΝΑ το δικό μας ID και τη σωστή θέση
##            creator = node.GetAttribute("CreatedBy")
##            loc = node.GetAttribute("Location")
##            
##            if creator == "MyDentalModule" and loc == keyword:
##                nodes_to_remove.append(node)
##
##        for node in nodes_to_remove:
##            slicer.mrmlScene.RemoveNode(node)
##            


    def implant_coords_exp(self):

        slicer_base = slicer.app.slicerHome   
        path = os.path.join(slicer_base, "implant_coords", self.ui.patientnamelabel.text)
        
        print(path)
        isExist = os.path.exists(path)
        if not isExist:
            os.makedirs(path)
            slicer.util.infoDisplay("Οι συντεταγμένες του εμφυτεύματος αποθηκεύτηκαν(The implant coordinates saved)!")
            #print("The new directory:", path, "is created!")
        else:
            slicer.util.infoDisplay("Οι συντεταγμένες του εμφυτεύματος αποθηκεύτηκαν(The implant coordinates saved)!")
            #print("The new directory:", path, "is not created!")
            exit
         
        implant_location=self.ui.locationcomboBox.currentText

        markupsNode = slicer.util.getNode(self.ui.pointListComboBox.currentNode().GetName())

        file_name = path + '/' + implant_location +'.csv'        
        
        #print(file_name)

        slicer.modules.markups.logic().ExportControlPointsToCSV(markupsNode, file_name)
        

        


    def implant_coords_imp(self):

        slicer_base = slicer.app.slicerHome
        path = os.path.join(slicer_base, "implant_coords", self.ui.patientnamelabel.text)

        
        isExist = os.path.exists(path)
        if not isExist:
            os.makedirs(path)
            print("The new directory:", path, "is created!")
        else:
            print("The new directory:", path, "is not created!")
            exit
         
        implant_location=self.ui.locationcomboBox.currentText
        newname="_" + implant_location
        markupsNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsCurveNode", newname)
        file_name = path + '/' + implant_location +'.csv'       

        slicer.app.layoutManager().setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutOneUpRedSliceView)
        slicer.modules.markups.logic().ImportControlPointsFromCSV(markupsNode, file_name)




    def onMarkupsToModelNodeChanged(self):

        # Καθαρισμός ενεργού placement πριν το update
        selectionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLSelectionNodeCombination")
        if selectionNode:
            selectionNode.SetActivePlaceNodeID("")
        
        interactionNode = slicer.app.applicationLogic().GetInteractionNode()
        if interactionNode:
            interactionNode.SetCurrentInteractionMode(slicer.vtkMRMLInteractionNode.ViewTransform)        

        

        self.currentMarkupsToModelNode = self.ui.markupsToModelComboBox.currentNode()

        if self.currentMarkupsToModelNode:
            # If this is a new node, initialize defaults
            if self.currentMarkupsToModelNode.GetName().startswith("vtkMRMLMarkupsToModelNode"):
                self.currentMarkupsToModelNode.SetTubeRadius(0.0)
                self.currentMarkupsToModelNode.SetTubeNumberOfSides(20)
                self.currentMarkupsToModelNode.SetTubeCapping(True)
                self.currentMarkupsToModelNode.SetAndObserveInputNodeID(None)
                self.currentMarkupsToModelNode.SetAndObserveOutputModelNodeID(None)
                self.currentMarkupsToModelNode.SetAttribute("Location", "None")
                self.currentMarkupsToModelNode.SetAttribute("TargetDistance", "0")

        self.updateUI()


    def updateUI(self):

        
         
        
        if not self.currentMarkupsToModelNode:
            # Reset UI to defaults
            self.ui.tubeRadiusSpinbox.setValue(0)
            self.ui.tubeSidesSpinBox.setValue(20)
            self.ui.tubeCappingCheckBox.setChecked(True)
            self.ui.pointDistanceSpinBox.setValue(0)
            self.ui.pointListComboBox.setCurrentNode(None)
            self.ui.locationcomboBox.setCurrentText("None")            
            return

        # Restore tube parameters
        self.ui.tubeRadiusSpinbox.setValue(self.currentMarkupsToModelNode.GetTubeRadius())
        self.ui.tubeSidesSpinBox.setValue(self.currentMarkupsToModelNode.GetTubeNumberOfSides())
        self.ui.tubeCappingCheckBox.setChecked(self.currentMarkupsToModelNode.GetTubeCapping())

        # Restore location
        location = self.currentMarkupsToModelNode.GetAttribute("Location")
        if location:
            self.ui.locationcomboBox.setCurrentText(location)
        else:
            self.ui.locationcomboBox.setCurrentText("None")

        # Restore target distance
        targetDistance = self.currentMarkupsToModelNode.GetAttribute("TargetDistance")
        if targetDistance is not None:
            self.ui.pointDistanceSpinBox.setValue(float(targetDistance))

        # Restore input node
        inputNode = self.currentMarkupsToModelNode.GetInputNode()


        # ΜΠΛΟΚΑΡΟΥΜΕ τα σήματα για να μην τρέξει η syncPlainToNodeCombo
        self.ui.plainpointListComboBox.blockSignals(True)
        
        if inputNode:
            self.ui.plainpointListComboBox.setCurrentText(inputNode.GetName())
            
            self.ui.pointListComboBox.setCurrentNode(inputNode)
        else:
            self.ui.pointListComboBox.setCurrentNode(None)
            self.ui.plainpointListComboBox.setCurrentText("None")

            # ΞΕΚΛΕΙΔΩΝΟΥΜΕ τα σήματα
        self.ui.plainpointListComboBox.blockSignals(False)


    def onNodAdd(self, addedNode):
        if isinstance(addedNode, slicer.vtkMRMLMarkupsToModelNode):
            addedNode.SetTubeRadius(0.0)
            addedNode.SetTubeNumberOfSides(20)
            addedNode.SetTubeCapping(True)
            addedNode.SetAndObserveInputNodeID(None)
            addedNode.SetAndObserveOutputModelNodeID(None)
            addedNode.SetAttribute("TargetDistance", "0")
            addedNode.SetAttribute("Location", "None")



    def onApply(self):
        if not self.currentMarkupsToModelNode or not isinstance(self.currentMarkupsToModelNode, slicer.vtkMRMLMarkupsToModelNode):
            slicer.util.errorDisplay("Invalid MarkupsToModel node selected.")
            return

        # Configure node as curve
        self.currentMarkupsToModelNode.SetModelType(self.currentMarkupsToModelNode.Curve)

        # Update parameters
        self.currentMarkupsToModelNode.SetTubeRadius(self.ui.tubeRadiusSpinbox.value)
        self.currentMarkupsToModelNode.SetTubeNumberOfSides(self.ui.tubeSidesSpinBox.value)
        self.currentMarkupsToModelNode.SetTubeCapping(self.ui.tubeCappingCheckBox.isChecked())

        # Save location
        location_name = self.ui.locationcomboBox.currentText.strip()
        if not location_name or location_name.lower() == "none":
            slicer.util.errorDisplay("Please select a valid Location before applying.")
            return
        self.currentMarkupsToModelNode.SetAttribute("Location", location_name)

        # Ensure input node is set
        pointListNodeID = self.ui.pointListComboBox.currentNodeID
        if not pointListNodeID:
            slicer.util.errorDisplay("No point list selected.")
            return
        self.currentMarkupsToModelNode.SetAndObserveInputNodeID(pointListNodeID)

        # Find or create output model by location name
        existing_models = [
            node for node in slicer.util.getNodesByClass("vtkMRMLModelNode")
            if node.GetName() == location_name
        ]
        if existing_models:
            outputModelNode = existing_models[0]
        else:
            outputModelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", location_name)

        self.currentMarkupsToModelNode.SetAndObserveOutputModelNodeID(outputModelNode.GetID())

        # Save target distance
        targetDistance = self.ui.pointDistanceSpinBox.value
        self.currentMarkupsToModelNode.SetAttribute("TargetDistance", str(targetDistance))

        # Adjust points
        pointListNode = self.ui.pointListComboBox.currentNode()
        if pointListNode:
            self.adjust_points_to_maintain_distance(pointListNode, targetDistance)

        # Generate model
        slicer.modules.markupstomodel.logic().UpdateOutputModel(self.currentMarkupsToModelNode)

        # Set display properties
        displayNode = outputModelNode.GetDisplayNode()
        if displayNode:
            displayNode.SetOpacity(1.0)
            displayNode.SetVisibility3D(True)
            displayNode.SetVisibility2D(True)

        slicer.util.infoDisplay("Pre_implant updated!")
        self.FilterTreeItems_2()

        

    def onnewpoint(self):       
       
        placeModePersistence = 1
        slicer.modules.markups.logic().StartPlaceMode(placeModePersistence) # Ensure 'Place multiple control points' is active

            

    def onPointListChanged(self, node):
            """Καλείται αυτόματα όταν ο χρήστης αλλάζει Point List στο UI"""
            self.startLiveNerveMonitoring(node)

    def startLiveNerveMonitoring(self, pointListNode):
        # 1. Αν είναι το ίδιο node που ήδη παρακολουθούμε, δεν κάνουμε τίποτα
        if pointListNode == self.observedPointListNode:
            return
            
        # 2. Αν παρακολουθούσαμε άλλο node πριν, αφαιρούμε τον παλιό observer με ασφάλεια
        self.stopLiveNerveMonitoring()
        
        if not pointListNode:
            return
            
        # 3. Σύνδεση του νέου Observer και αποθήκευση του Node και του Tag
        self.observedPointListNode = pointListNode
        self.pointListObserverTag = pointListNode.AddObserver(
            slicer.vtkMRMLMarkupsNode.PointModifiedEvent, 
            self.onPointModified
        )
        print(f"Ξεκίνησε η live παρακολούθηση για το: {pointListNode.GetName()}")
        
        # Κάνουμε και μια πρώτη μέτρηση αμέσως μόλις επιλεγεί
        self.onPointModified(pointListNode, None)

    def stopLiveNerveMonitoring(self):
        """Αφαιρεί τον observer από το προηγούμενο node για να μην έχουμε memory leaks"""
        if self.observedPointListNode and self.pointListObserverTag is not None:
            try:
                self.observedPointListNode.RemoveObserver(self.pointListObserverTag)
                print(f"Σταμάτησε η παρακολούθηση για το: {self.observedPointListNode.GetName()}")
            except Exception as e:
                print(f"Σφάλμα κατά την αφαίρεση του observer: {e}")
                
        self.observedPointListNode = None
        self.pointListObserverTag = None

    def onPointModified(self, caller, event):
        # 1. Λήψη και καθαρισμός κειμένου από το UI
        selected_jaw = self.ui.selectjawcomboBox.currentText.strip()

        # 2. Ασφαλής έλεγχος αν πρόκειται για την κάτω γνάθο
        is_lower = "lower" in selected_jaw.lower() or "κάτω" in selected_jaw.lower() or "κατω" in selected_jaw.lower()

        if is_lower:
            pointListNode = caller
            if pointListNode.GetNumberOfControlPoints() < 1:
                return

            # Λήψη του πρώτου σημείου (Point 0) σε World coordinates (RAS)
            pointWorld = [0.0, 0.0, 0.0]
            pointListNode.GetNthControlPointPositionWorld(0, pointWorld)

            # Έλεγχος αν υπάρχει το νεύρο
            nerveNode = slicer.mrmlScene.GetFirstNodeByName("Mandibular canal")
            if not nerveNode:
                self.ui.liveDistanceLabel.setText("Νεύρο: Δεν βρέθηκε 'Mandibular canal'")
                self.ui.liveDistanceLabel.setStyleSheet("color: orange; font-weight: bold;")
                return

            try:
                # Υπολογισμός απόστασης
                nerveSurfaceWorld = nerveNode.GetPolyData()
                
                if nerveNode.GetParentTransformNode():
                    transformModelToWorld = vtk.vtkGeneralTransform()
                    slicer.vtkMRMLTransformNode.GetTransformBetweenNodes(nerveNode.GetParentTransformNode(), None, transformModelToWorld)
                    polyTransformToWorld = vtk.vtkTransformPolyDataFilter()
                    polyTransformToWorld.SetTransform(transformModelToWorld)
                    polyTransformToWorld.SetInputData(nerveNode.GetPolyData())
                    polyTransformToWorld.Update()
                    nerveSurfaceWorld = polyTransformToWorld.GetOutput()

                distanceFilter = vtk.vtkImplicitPolyDataDistance()
                distanceFilter.SetInput(nerveSurfaceWorld)
                
                dist = abs(distanceFilter.EvaluateFunction(pointWorld))

                # Ενημέρωση του UI με οπτική προειδοποίηση
                self.ui.liveDistanceLabel.setText(f"Απόσταση από νεύρο: {dist:.2f} mm")
                
                if dist < 2.0:
                    self.ui.liveDistanceLabel.setStyleSheet("color: red; font-weight: bold;")
                else:
                    self.ui.liveDistanceLabel.setStyleSheet("color: green; font-weight: bold;")

            except Exception as e:
                print(f"Live distance error: {str(e)}")

        else:
            # Αν είναι Upper ή οτιδήποτε άλλο, η ετικέτα αδειάζει τελείως
            self.ui.liveDistanceLabel.setText("")



    def adjust_points_to_maintain_distance(self, pointListNode, targetDistance):
        import numpy as np

        numPoints = pointListNode.GetNumberOfControlPoints()
        if numPoints < 2:
            return

        # --- ΑΠΕΝΕΡΓΟΠΟΙΗΣΗ EVENTS ---
        # Μπλοκάρουμε τα events για να μην ενεργοποιηθεί ο observer την ώρα που αλλάζουμε τα σημεία
        wasModifying = pointListNode.StartModify() 

        points = []
        for i in range(numPoints):
            point = [0.0, 0.0, 0.0]
            pointListNode.GetNthControlPointPosition(i, point)
            points.append(point)

        adjustedPoints = [points[0]]
        for i in range(1, len(points)):
            direction = np.array(points[i]) - np.array(adjustedPoints[-1])
            directionLength = np.linalg.norm(direction)
            if directionLength > 0:
                direction = direction / directionLength
            newPoint = np.array(adjustedPoints[-1]) + direction * targetDistance
            adjustedPoints.append(newPoint.tolist())

        pointListNode.RemoveAllControlPoints()
        for point in adjustedPoints:
            pointListNode.AddControlPoint(point)

        # --- ΕΠΑΝΕΝΕΡΓΟΠΟΙΗΣΗ EVENTS ---
        pointListNode.EndModify(wasModifying)


    def sortPointsByJaw(self, pointListNode, jawType="Lower"):
        if pointListNode.GetNumberOfControlPoints() < 2:
            return

        p0 = [0,0,0]
        p1 = [0,0,0]
        pointListNode.GetNthControlPointPosition(0, p0)
        pointListNode.GetNthControlPointPosition(1, p1)

        # Στην κάτω γνάθο, το Crown (p1) πρέπει να είναι πιο "ψηλά" (μεγαλύτερο Z)
        # Στην άνω γνάθο, το Crown (p1) πρέπει να είναι πιο "χαμηλά" (μικρότερο Z)
        needs_flip = False
        if jawType == "Lower" and p0[2] > p1[2]:
            needs_flip = True
        elif jawType == "Upper" and p0[2] < p1[2]:
            needs_flip = True

        if needs_flip:
            pointListNode.SetNthControlPointPosition(0, p1[0], p1[1], p1[2])
            pointListNode.SetNthControlPointPosition(1, p0[0], p0[1], p0[2])


    
    def alignModelToVector(self, modelNode, pointListNode, jawType="Lower"):
           
        # 1. Λήψη θέσων
        p_apex = [0.0, 0.0, 0.0]
        p_crown = [0.0, 0.0, 0.0]
        pointListNode.GetNthControlPointPosition(0, p_apex)
        pointListNode.GetNthControlPointPosition(1, p_crown)

        # 2. Υπολογισμός κατεύθυνσης
        direction = np.array(p_crown) - np.array(p_apex)
        length = np.linalg.norm(direction)
        if length == 0: 
           return None
        unit_dir = direction / length

        # 3. Αρχικός άξονας μοντέλου
        source_axis = np.array([0, 0, 1])
        dot = np.dot(source_axis, unit_dir)

        transform = vtk.vtkTransform()

        # 4. Υπολογισμός περιστροφής (Quaternion-based logic)
        if dot < -0.999:
           transform.RotateWXYZ(180, 1, 0, 0)
        elif dot < 0.999:
           axis = np.cross(source_axis, unit_dir)
           axis /= np.linalg.norm(axis)
           angle = np.degrees(np.arccos(dot))
           transform.RotateWXYZ(angle, *axis)

        # 5. Μεταφορά στο Apex
        # ΠΡΟΣΟΧΗ: Το Translate πρέπει να γίνει ΜΕΤΑ το rotation αν θέλεις 
        # το 0,0,0 του μοντέλου να κάτσει ακριβώς στο p_apex
        transform.Translate(p_apex) 

        # 6. Δημιουργία και σύνδεση Transform Node
        transformNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLTransformNode")
        transformNode.SetAndObserveTransformToParent(transform)

        # Εδώ είναι η διόρθωση που επισήμανες:
        modelNode.SetAndObserveTransformNodeID(transformNode.GetID()) 

        # Και η επιστροφή του node για μετέπειτα χρήση
        return transformNode


    def FilterTreeItems(self):
        shNode = slicer.vtkMRMLSubjectHierarchyNode.GetSubjectHierarchyNode(slicer.mrmlScene)

        categoryName = "FilteredNodes"  # Unified category for both types

        # Assign category to relevant MODEL nodes
        for modelNode in slicer.util.getNodesByClass("vtkMRMLModelNode"):
            name = modelNode.GetName().lower()
            #if "implant" in name or "ring" in name or "axis" in name:            
            if any(keyword in name for keyword in ["implant", "ring", "axis"]):
                shItemID = shNode.GetItemByDataNode(modelNode)
                if shItemID:
                    shNode.SetItemAttribute(shItemID, "Category", categoryName)

        # Assign category to relevant TRANSFORM nodes
        for transformNode in slicer.util.getNodesByClass("vtkMRMLTransformNode"):
            name = transformNode.GetName().lower()
            #if any(keyword in name for keyword in ["unit"]):
            if "unit" in name:  # Only transforms with 'Unit' 
                shItemID = shNode.GetItemByDataNode(transformNode)
                if shItemID:
                    shNode.SetItemAttribute(shItemID, "Category", categoryName)

        # Refresh the subject hierarchy tree filter
        tree = self.ui.ImplantSubjectHierarchyTreeView
        tree.setMRMLScene(None)  # Temporarily detach to clear previous filters
        tree.addItemAttributeFilter("Category", categoryName)  # Apply updated filter
        tree.setContextMenuEnabled(True)
        tree.setMRMLScene(slicer.mrmlScene)  # Re-attach scene to refresh
        

    def FilterTreeItems_2(self):
            shNode = slicer.vtkMRMLSubjectHierarchyNode.GetSubjectHierarchyNode(slicer.mrmlScene)

            categoryName = "FilteredNodes_2"  # Unified category for both types

            # Assign category to relevant MODEL nodes
            for modelNode in slicer.util.getNodesByClass("vtkMRMLModelNode"):
                name = modelNode.GetName().lower()
                if any(keyword in name for keyword in ["maxilla", "upper", "lower","mandible","canal","model", "v", "guide"]):               
                    shItemID = shNode.GetItemByDataNode(modelNode)
                    if shItemID:
                        shNode.SetItemAttribute(shItemID, "Category", categoryName)

            # Assign category to relevant TRANSFORM nodes
            for markupsNode in slicer.util.getNodesByClass("vtkMRMLMarkupsFiducialNode"):
                name = markupsNode.GetName().lower()
                if "p" in name:  # Only transforms with 'p'
                    shItemID = shNode.GetItemByDataNode(markupsNode)
                    if shItemID:
                        shNode.SetItemAttribute(shItemID, "Category", categoryName)

            # Refresh the subject hierarchy tree filter
            tree = self.ui.RestSubjectHierarchyTreeView
            tree.setMRMLScene(None)  # Temporarily detach to clear previous filters
            tree.addItemAttributeFilter("Category", categoryName)  # Apply updated filter
            tree.setContextMenuEnabled(True)
            tree.setMRMLScene(slicer.mrmlScene)  # Re-attach scene to refresh
    



    def createCenteredSolidTaperedTube(self,D1, D2, length):
        # Compute taper angle
        angle_rad = math.atan((D1 - D2) / (2 * length))
        taper_angle_deg = math.degrees(angle_rad)
        print(f"Taper angle: {taper_angle_deg:.2f} degrees")

        resolution = 60

        # Base circle
        circle1 = vtk.vtkRegularPolygonSource()
        circle1.SetRadius(D1 / 2.0)
        circle1.SetNumberOfSides(resolution)
        circle1.SetCenter(0, 0, 0)
        circle1.GeneratePolygonOff()
        circle1.Update()

        # Top circle
        circle2 = vtk.vtkRegularPolygonSource()
        circle2.SetRadius(D2 / 2.0)
        circle2.SetNumberOfSides(resolution)
        circle2.SetCenter(0, 0, length)
        circle2.GeneratePolygonOff()
        circle2.Update()

        # Side surface
        appendEdges = vtk.vtkAppendPolyData()
        appendEdges.AddInputData(circle1.GetOutput())
        appendEdges.AddInputData(circle2.GetOutput())
        appendEdges.Update()

        tube = vtk.vtkRuledSurfaceFilter()
        tube.SetInputData(appendEdges.GetOutput())
        tube.SetResolution(resolution, 1)
        tube.SetRuledModeToResample()
        tube.Update()

        # Caps
        cap1 = vtk.vtkDiskSource()
        cap1.SetInnerRadius(0.0)
        cap1.SetOuterRadius(D1 / 2.0)
        cap1.SetRadialResolution(1)
        cap1.SetCircumferentialResolution(resolution)
        cap1.Update()

        cap2 = vtk.vtkDiskSource()
        cap2.SetInnerRadius(0.0)
        cap2.SetOuterRadius(D2 / 2.0)
        cap2.SetRadialResolution(1)
        cap2.SetCircumferentialResolution(resolution)
        cap2.Update()

        transform = vtk.vtkTransform()
        transform.Translate(0, 0, length)
        transformFilter = vtk.vtkTransformPolyDataFilter()
        transformFilter.SetTransform(transform)
        transformFilter.SetInputData(cap2.GetOutput())
        transformFilter.Update()

        # Combine all parts
        combined = vtk.vtkAppendPolyData()
        combined.AddInputData(tube.GetOutput())
        combined.AddInputData(cap1.GetOutput())
        combined.AddInputData(transformFilter.GetOutput())
        combined.Update()

        # Clean up
        clean = vtk.vtkCleanPolyData()
        clean.SetInputData(combined.GetOutput())
        clean.Update()

        # Center the model
        polyData = clean.GetOutput()
        bounds = [0]*6
        polyData.GetBounds(bounds)
        center = [
            (bounds[0] + bounds[1]) / 2.0,
            (bounds[2] + bounds[3]) / 2.0,
            (bounds[4] + bounds[5]) / 2.0,
        ]

        transformCenter = vtk.vtkTransform()
        transformCenter.Translate(-center[0], -center[1], -center[2])

        transformCenterFilter = vtk.vtkTransformPolyDataFilter()
        transformCenterFilter.SetTransform(transformCenter)
        transformCenterFilter.SetInputData(polyData)
        transformCenterFilter.Update()

        # Create model node
        modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "CenteredCappedTaperedTube")
        modelNode.SetAndObservePolyData(transformCenterFilter.GetOutput())

        displayNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelDisplayNode")
        slicer.mrmlScene.AddNode(displayNode)
        modelNode.SetAndObserveDisplayNodeID(displayNode.GetID())
        displayNode.SetColor(0.2, 1.0, 0.8)
        displayNode.SetOpacity(1.0)
        displayNode.SetVisibility2D(True)
        displayNode.SetVisibility3D(True)

        slicer.util.resetThreeDViews()

        return taper_angle_deg, modelNode


        
    def createimplantaxis(self, radius, height, resolution):
        axisnode = vtk.vtkCylinderSource()
        axisnode.SetRadius(radius)
        axisnode.SetHeight(height)
        axisnode.SetResolution(resolution)
        axisnode.Update()

        # Rotate from Y-axis to Z-axis
        transform = vtk.vtkTransform()
        transform.RotateX(-90)
        transformFilter = vtk.vtkTransformPolyDataFilter()
        transformFilter.SetTransform(transform)
        transformFilter.SetInputConnection(axisnode.GetOutputPort())
        transformFilter.Update()

        # Clean the result
        clean = vtk.vtkCleanPolyData()
        clean.SetInputData(transformFilter.GetOutput())
        clean.Update()

        # Center the model
        polyData = clean.GetOutput()
        bounds = [0]*6
        polyData.GetBounds(bounds)
        center = [
            (bounds[0] + bounds[1]) / 2.0,
            (bounds[2] + bounds[3]) / 2.0,
            (bounds[4] + bounds[5]) / 2.0,
        ]

        transformCenter = vtk.vtkTransform()
        transformCenter.Translate(-center[0], -center[1], -center[2])

        transformCenterFilter = vtk.vtkTransformPolyDataFilter()
        transformCenterFilter.SetTransform(transformCenter)
        transformCenterFilter.SetInputData(polyData)
        transformCenterFilter.Update()        

        modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", 'Implant Axis')
        modelNode.SetAndObservePolyData(transformFilter.GetOutput())

        displayNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelDisplayNode")
        slicer.mrmlScene.AddNode(displayNode)
        modelNode.SetAndObserveDisplayNodeID(displayNode.GetID())
        displayNode.SetColor(0.2, 0.6, 1.1)
        displayNode.SetOpacity(1.0)
        displayNode.SetVisibility2D(True)
        displayNode.SetVisibility3D(True)

        slicer.util.resetThreeDViews()

        return radius, height, resolution, modelNode



    def createHollowTaperedTube(self, OD1, OD2, ID1, ID2, height, pointListNode=None,jawType="Lower"):
        resolution = 60

        # Outer bottom circle
        outerBottom = vtk.vtkRegularPolygonSource()
        outerBottom.SetRadius(OD1 / 2.0)
        outerBottom.SetNumberOfSides(resolution)
        outerBottom.SetCenter(0, 0, 0)
        outerBottom.GeneratePolygonOff()
        outerBottom.Update()
        #print(outerBottom)

        # Outer top circle
        outerTop = vtk.vtkRegularPolygonSource()
        outerTop.SetRadius(OD2 / 2.0)
        outerTop.SetNumberOfSides(resolution)
        outerTop.SetCenter(0, 0, height)
        outerTop.GeneratePolygonOff()
        outerTop.Update()
        #print(outerTop)

        # Inner bottom circle (reversed)
        innerBottom = vtk.vtkRegularPolygonSource()
        innerBottom.SetRadius(ID1 / 2.0)
        innerBottom.SetNumberOfSides(resolution)
        innerBottom.SetCenter(0, 0, 0)
        innerBottom.GeneratePolygonOff()
        innerBottom.Update()
        #print(innerBottom)

        # Reverse the inner bottom circle direction
        revInnerBottom = vtk.vtkReverseSense()
        revInnerBottom.SetInputData(innerBottom.GetOutput())
        revInnerBottom.ReverseCellsOn()
        revInnerBottom.ReverseNormalsOn()
        revInnerBottom.Update()
        
        # Inner top circle (reversed)
        innerTop = vtk.vtkRegularPolygonSource()
        innerTop.SetRadius(ID2 / 2.0)
        innerTop.SetNumberOfSides(resolution)
        innerTop.SetCenter(0, 0, height)
        innerTop.GeneratePolygonOff()
        innerTop.Update()

        revInnerTop = vtk.vtkReverseSense()
        revInnerTop.SetInputData(innerTop.GetOutput())
        revInnerTop.ReverseCellsOn()
        revInnerTop.ReverseNormalsOn()
        revInnerTop.Update()

        # Loft outer wall
        appendOuter = vtk.vtkAppendPolyData()
        appendOuter.AddInputData(outerBottom.GetOutput())
        appendOuter.AddInputData(outerTop.GetOutput())
        appendOuter.Update()

        outerWall = vtk.vtkRuledSurfaceFilter()
        outerWall.SetInputData(appendOuter.GetOutput())
        outerWall.SetResolution(resolution, 1)
        outerWall.SetRuledModeToResample()
        outerWall.Update()

        # Loft inner wall (reversed to face inward)
        appendInner = vtk.vtkAppendPolyData()
        appendInner.AddInputData(revInnerBottom.GetOutput())
        appendInner.AddInputData(revInnerTop.GetOutput())
        appendInner.Update()

        innerWall = vtk.vtkRuledSurfaceFilter()
        innerWall.SetInputData(appendInner.GetOutput())
        innerWall.SetResolution(resolution, 1)
        innerWall.SetRuledModeToResample()
        innerWall.Update()

        # Cap bottom ring
        capBottom = vtk.vtkDiskSource()
        capBottom.SetInnerRadius(ID1 / 2.0)
        capBottom.SetOuterRadius(OD1 / 2.0)
        capBottom.SetRadialResolution(1)
        capBottom.SetCircumferentialResolution(resolution)
        capBottom.Update()

        # Cap top ring (translated up)
        capTop = vtk.vtkDiskSource()
        capTop.SetInnerRadius(ID2 / 2.0)
        capTop.SetOuterRadius(OD2 / 2.0)
        capTop.SetRadialResolution(1)
        capTop.SetCircumferentialResolution(resolution)
        capTop.Update()

        transformTop = vtk.vtkTransform()
        transformTop.Translate(0, 0, height)
        transformTopFilter = vtk.vtkTransformPolyDataFilter()
        transformTopFilter.SetTransform(transformTop)
        transformTopFilter.SetInputData(capTop.GetOutput())
        transformTopFilter.Update()

        # Combine all surfaces
        combined = vtk.vtkAppendPolyData()
        combined.AddInputData(outerWall.GetOutput())
        combined.AddInputData(innerWall.GetOutput())
        combined.AddInputData(capBottom.GetOutput())
        combined.AddInputData(transformTopFilter.GetOutput())
        combined.Update()

        # Clean the result
        clean = vtk.vtkCleanPolyData()
        clean.SetInputData(combined.GetOutput())
        clean.Update()

        # Center the model
        polyData = clean.GetOutput()
        bounds = [0]*6
        polyData.GetBounds(bounds)
        center = [
            (bounds[0] + bounds[1]) / 2.0,
            (bounds[2] + bounds[3]) / 2.0,
            (bounds[4] + bounds[5]) / 2.0,
        ]

        transformCenter = vtk.vtkTransform()
        transformCenter.Translate(-center[0], -center[1], -center[2])

        transformCenterFilter = vtk.vtkTransformPolyDataFilter()
        transformCenterFilter.SetTransform(transformCenter)
        transformCenterFilter.SetInputData(polyData)
        transformCenterFilter.Update()

        # Create Slicer model
        modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", "HollowTaperedTube")
        modelNode.SetAndObservePolyData(transformCenterFilter.GetOutput())
       

        # Align to vector if pointListNode is provided
        if pointListNode:
            self.alignModelToVector(modelNode, pointListNode,jawType=jawType)
            
        displayNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelDisplayNode")
        slicer.mrmlScene.AddNode(displayNode)
        modelNode.SetAndObserveDisplayNodeID(displayNode.GetID())
        displayNode.SetColor(0.2, 0.6, 1.0)  # orange
        displayNode.SetOpacity(1.0)
        displayNode.SetVisibility2D(True)        
        displayNode.SetVisibility3D(True)

        slicer.util.resetThreeDViews()
            

        return modelNode, outerBottom, outerTop,innerBottom     
    

    def createimplantcylinder(self, radius, height, resolution, pointListNode=None, jawType="Lower"):
        import vtk
        import numpy as np

        # Create cylinder
        axisnode = vtk.vtkCylinderSource()
        axisnode.SetRadius(radius)
        axisnode.SetHeight(height)
        axisnode.SetResolution(resolution)
        axisnode.Update()

        # Rotate from Y-axis to Z-axis
        transform = vtk.vtkTransform()
        transform.RotateX(-90)
        transformFilter = vtk.vtkTransformPolyDataFilter()
        transformFilter.SetTransform(transform)
        transformFilter.SetInputConnection(axisnode.GetOutputPort())
        transformFilter.Update()

        # Clean and center
        clean = vtk.vtkCleanPolyData()
        clean.SetInputData(transformFilter.GetOutput())
        clean.Update()

        polyData = clean.GetOutput()
        bounds = [0]*6
        polyData.GetBounds(bounds)
        center = [(bounds[i] + bounds[i+1]) / 2.0 for i in range(0, 6, 2)]

        transformCenter = vtk.vtkTransform()
        transformCenter.Translate(-center[0], -center[1], -center[2])

        transformCenterFilter = vtk.vtkTransformPolyDataFilter()
        transformCenterFilter.SetTransform(transformCenter)
        transformCenterFilter.SetInputData(polyData)
        transformCenterFilter.Update()

        # Create model node
        modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", 'Implant Cylinder')
        modelNode.SetAndObservePolyData(transformCenterFilter.GetOutput())

        # Align to vector if pointListNode is provided
        if pointListNode:
            self.alignModelToVector(modelNode, pointListNode,jawType=jawType)


        displayNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelDisplayNode")
        slicer.mrmlScene.AddNode(displayNode)
        modelNode.SetAndObserveDisplayNodeID(displayNode.GetID())
        displayNode.SetVisibility2D(False)
        displayNode.SetVisibility3D(False)

        slicer.util.resetThreeDViews()    

        return radius, height, resolution, modelNode   

    def onmodifypoints(self):
        
        pointName = self.ui.plainpointListComboBox.currentText
        
        
        node = slicer.mrmlScene.GetFirstNodeByName(pointName)
        if node:
            slicer.mrmlScene.RemoveNode(node)
            print(f"Node {pointName} removed.")

        
        self.ui.plainpointListComboBox.setCurrentText('None')
        
        interactionNode = slicer.mrmlScene.GetNodeByID("vtkMRMLInteractionNodeCombination")
        if interactionNode:
            interactionNode.SetCurrentInteractionMode(slicer.vtkMRMLInteractionNode.ViewTransform)
        
        slicer.util.infoDisplay(f"Points for {pointName} cleared.")
 
        for modelNode in slicer.util.getNodesByClass("vtkMRMLModelNode"):
            name = modelNode.GetName()
            if name == self.ui.locationcomboBox.currentText:
                slicer.mrmlScene.RemoveNode(modelNode)
                self.FilterTreeItems_2()



    def createGenericImplant(self):
        """Η κεντρική συνάρτηση δημιουργίας - Με ενσωματωμένο Debugging & strict checks"""
        
        # 1. Ασφαλής λήψη δεδομένων από το UI (Υποστηρίζει properties και μεθόδους)
        try:
            raw_jaw = self.ui.selectjawcomboBox.currentText
            if callable(raw_jaw):
                raw_jaw = raw_jaw()
        except Exception as e:
            raw_jaw = ""
            print(f"[ERROR] Δεν ήταν δυνατή η ανάγνωση του selectjawcomboBox: {str(e)}")
            
        raw_jaw = str(raw_jaw).strip() if raw_jaw else ""
        
        selected_brand = self.ui.selectbrandcomboBox.currentText
        selected_system = self.ui.selectimplantsystemcomboBox.currentText
        selected_implant = self.ui.selectimplantcomboBox.currentText
        location_text = self.ui.locationcomboBox.currentText
        pointListNode = self.ui.pointListComboBox.currentNode() 

        # --- ΚΡΙΣΙΜΟ: Απόλυτα αυστηρή κανονικοποίηση της Γνάθου ---
        raw_jaw_lower = raw_jaw.lower()
        is_lower = False
        
        if any(word in raw_jaw_lower for word in ["κάτω", "κατω", "lower"]):
            is_lower = True
        elif any(word in raw_jaw_lower for word in ["άνω", "ανω", "upper"]):
            is_lower = False
        else:
            # Fallback σε περίπτωση που η ετικέτα είναι άδεια ή περίεργη
            is_lower = False 

        normalized_jaw = "Lower" if is_lower else "Upper"

        # --- ΕΚΤΥΠΩΣΗ DEBUGGING ΣΤΗΝ ΚΟΝΣΟΛΑ (Ctrl + 3) ---
        print("\n" + "="*40)
        print("=== IMPLANT CREATION DEBUGGING ===")
        print(f"1. Κείμενο από UI: '{raw_jaw}'")
        print(f"2. Ανιχνεύθηκε Κάτω Γνάθος; -> {is_lower}")
        print(f"3. Εσωτερική μεταβλητή (normalized_jaw): '{normalized_jaw}'")
        print("="*40 + "\n")

        # 2. Safety checks
        if any(x in [None, 'None', ''] for x in [raw_jaw, selected_brand, selected_implant, location_text]):
            slicer.util.errorDisplay("Συμπληρώστε όλες τις επιλογές!")
            return
        if not pointListNode:
            slicer.util.errorDisplay("Επιλέξτε Point List!")
            return

        # 3. Λήψη Pre-implant node
        try:
            preimpl = slicer.util.getNode(location_text)
            if preimpl.GetDisplayNode():
                preimpl.GetDisplayNode().SetVisibility(False)
        except:
            slicer.util.errorDisplay(f"Δεν βρέθηκε η θέση {location_text}")
            return

        # 4. Δεδομένα
        d_top = self.ui.dTopSpinBox.value
        d_base = self.ui.dBaseSpinBox.value
        length = self.ui.lengthSpinBox.value
        offset = self.ui.offsetSpinBox.value
        
        ring_OD = self.ui.ringODSpinBox.value
        ring_ID = self.ui.ringIDSpinBox.value
        ring_H = self.ui.ringHeightSpinBox.value

        # 5. Υπολογισμός Z-Offset
        z_multiplier = 1 if is_lower else -1
        final_offset = offset * z_multiplier

        # 6. Δημιουργία Μοντέλων
        self.sortPointsByJaw(pointListNode, normalized_jaw)

        # Δυναμική αντιμετάθεση διαμέτρων ανάλογα με τη γνάθο
        if is_lower:
            D1_final = d_base
            D2_final = d_top
            print(f"[DEBUG] Κάτω Γνάθος: Αντιμετάθεση διαμέτρων -> D1={D1_final} (Base), D2={D2_final} (Top)")
        else:
            D1_final = d_top
            D2_final = d_base
            print(f"[DEBUG] Άνω Γνάθος: Κανονικές διάμετροι -> D1={D1_final} (Top), D2={D2_final} (Base)")

        # Implant Body (Με τις σωστές διαμέτρους)
        _, implNode = self.createCenteredSolidTaperedTube(D1=D1_final, D2=D2_final, length=length)
        
        # Axis & Proxy
        _, _, _, axisNode = self.createimplantaxis(radius=0.5, height=50.0, resolution=60)
        _, _, _, proxyNode = self.createimplantcylinder(radius=d_top/2, height=length, 
                                                        resolution=60, pointListNode=pointListNode, jawType=normalized_jaw)
        
        # Guide Ring
        ringNode, _, _, _ = self.createHollowTaperedTube(OD1=ring_OD, OD2=ring_OD, ID1=ring_ID, ID2=ring_ID, 
                                                         height=ring_H, pointListNode=pointListNode, jawType=normalized_jaw)

        # 7. Transforms & Registration
        mainTransform = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLTransformNode", f"{preimpl.GetName()}_Transform")
        ringOffsetTransform = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLTransformNode", f"{preimpl.GetName()}_RingOffset")

        implNode.SetAndObserveTransformNodeID(mainTransform.GetID())
        axisNode.SetAndObserveTransformNodeID(mainTransform.GetID())
        proxyNode.SetAndObserveTransformNodeID(mainTransform.GetID())
        ringNode.SetAndObserveTransformNodeID(ringOffsetTransform.GetID())
        ringOffsetTransform.SetAndObserveTransformNodeID(mainTransform.GetID())

        matrix = vtk.vtkMatrix4x4()
        matrix.SetElement(2, 3, final_offset) 
        ringOffsetTransform.SetMatrixTransformToParent(matrix)

        # Registration
        try:
            import ModelRegistration
            mrLogic = ModelRegistration.ModelRegistrationLogic()
            mrLogic.run(proxyNode, preimpl, mainTransform)
        except Exception as e:
            print(f"Registration failed: {str(e)}")

        # 8. Cleanup & Naming
        base_name = preimpl.GetName()
        implNode.SetName(f"{base_name}_{selected_brand}_{selected_implant.replace('/', 'x')}_Implant")

        implNode.SetAttribute("ImplantLength", str(length))
        implNode.SetAttribute("ImplantBrand", selected_brand)
        implNode.SetAttribute("ImplantSystem", selected_system)
        
        ringNode.SetName(f"{base_name}_GuideRing")
        axisNode.SetName(f"{base_name}_Axis")
        proxyNode.SetName(f"{base_name}_Proxy")
        
        if proxyNode.GetDisplayNode():
            proxyNode.GetDisplayNode().SetVisibility(False)

        # --- Υπολογισμός Απόστασης Apex - Νεύρου ---
        if is_lower:
            nerveNode = slicer.mrmlScene.GetFirstNodeByName("Mandibular canal")
            if not nerveNode:
                slicer.util.infoDisplay(
                    f"Τοποθετήθηκε: {selected_brand} {selected_implant} στη θέση {base_name}\n"
                    f"(Προειδοποίηση: Το μοντέλο 'Mandibular canal' δεν εντοπίστηκε)"
                )
                return

            try:
                if nerveNode.GetParentTransformNode():
                    transformModelToWorld = vtk.vtkGeneralTransform()
                    slicer.vtkMRMLTransformNode.GetTransformBetweenNodes(nerveNode.GetParentTransformNode(), None, transformModelToWorld)
                    polyTransformToWorld = vtk.vtkTransformPolyDataFilter()
                    polyTransformToWorld.SetTransform(transformModelToWorld)
                    polyTransformToWorld.SetInputData(nerveNode.GetPolyData())
                    polyTransformToWorld.Update()
                    nerveSurfaceWorld = polyTransformToWorld.GetOutput()
                else:
                    nerveSurfaceWorld = nerveNode.GetPolyData()

                distanceFilter = vtk.vtkImplicitPolyDataDistance()
                distanceFilter.SetInput(nerveSurfaceWorld)

                length_str = implNode.GetAttribute("ImplantLength")
                length = float(length_str) if length_str else 10.0
                localApex = [0, 0, length/2 - length] 
                
                matrix = vtk.vtkMatrix4x4()
                mainTransform.GetMatrixTransformToWorld(matrix)
                worldApex = matrix.MultiplyPoint([localApex[0], localApex[1], localApex[2], 1])
                
                dist = distanceFilter.EvaluateFunction([worldApex[0], worldApex[1], worldApex[2]])

                slicer.util.infoDisplay(
                    f"Τοποθετήθηκε: {selected_brand} {selected_implant} στη θέση {base_name}\n"
                    f"Απόσταση Apex {base_name} από Νεύρο: {abs(dist):.2f} mm"
                )
            
            except Exception as e:
                slicer.util.infoDisplay(
                    f"Τοποθετήθηκε: {selected_brand} {selected_implant} στη θέση {base_name}\n"
                    f"(Σφάλμα υπολογισμού απόστασης: {str(e)})"
                )
        else:
            slicer.util.infoDisplay(f"Τοποθετήθηκε: {selected_brand} {selected_implant} στη θέση {base_name}")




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
        
            
    def setParameterNode(self, inputParameterNode: Optional[GenericImplCreatorParameterNode]) -> None:
        if self._parameterNode:
            try:
                self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            except Exception:
                pass
            self._parameterNodeGuiTag = None

        self._parameterNode = inputParameterNode

        if self._parameterNode:
            guiWrapper = GenericImplCreatorGui(self.ui)
            self._parameterNodeGuiTag = self._parameterNode.connectGui(guiWrapper)


# GenericImplCreatorLogic
#


class GenericImplCreatorLogic(ScriptedLoadableModuleLogic):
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
        return GenericImplCreatorParameterNode(super().getParameterNode())


# GenericImplCreatorTest
#

class GenericImplCreatorTest(ScriptedLoadableModuleTest):
    pass




