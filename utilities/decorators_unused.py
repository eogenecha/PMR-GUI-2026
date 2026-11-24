#---------------------------------------------------------------------------------------------------
#   decorators.py contains the decorators that can be used with certain functions
#   It allows classes to not have to implicitly deal with things like keeping track
#   of changes within itself, because it doesent add to the function
#---------------------------------------------------------------------------------------------------

from typing import Any, Callable

def track_changes(original_class): 
    original_class.attrs = {}
    orig_set_attr = original_class.__setattr__ 

    def __setattr__(self, name, value):
        self.attrs.update({name : value})
        orig_set_attr(self, name, value)
    
    def get_changes(self):
        return self.attrs
    
    def clear_changes(self):
        self.attrs.clear()

    original_class.__setattr__ = __setattr__
    original_class.get_changes = get_changes
    original_class.clear_changes = clear_changes

    return original_class
"""
class ParentTest(type):
    def __new__(cls, cls_name : str, cls_parents : tuple[type, ...], cls_attrs : dict[str, Any]):
        
        child =  super().__new__(cls, cls_name, cls_parents, cls_attrs)

        oldsetattr = child.__setattr__

        def new_setattr(self, name, value):
            self.changed_attrs.update({name : value})
            self.oldsetattr(self, name, value)

        def get_changes(self):
            return self.changed_attrs
    
        def clear_changes(self):
            self.changed_attrs.clear()

        cls_attrs.update({'__setattr__' : new_setattr,
                          'get_changes' : get_changes,
                          'clear_changes' : clear_changes,
                          'changed_attrs' : {},
                          'oldsetattr' : oldsetattr})

class Test2(metaclass=ParentTest): 
    def __init__(self) -> None:       
        self.name = "John" 
        self.lastname = "Doe" 
        self.address = "Milky way" 


hi2 = Test2()
hi2.clear_changes()

hi2.name = 'Changed me to this new value!'
hi2.lastname = 'Woah'

print(hi2.get_changes())
"""

if __name__ == 'main':
    @track_changes
    class TheTest: 
        def __init__(self) -> None:       
            self.name = "John" 
            self.lastname = "Doe" 
            self.address = "Milky way" 

    hi = TheTest() 

    hi.clear_changes()

    hi.name = 'Changed me to this new value!'
    hi.lastname = 'Woah'

    print(hi.get_changes())