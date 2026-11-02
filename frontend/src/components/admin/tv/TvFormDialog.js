import React from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from "@/components/ui/dialog";
import { useAuth } from "@/context/AuthContext";

// Diálogo de formulario con aviso de aprobación según rol
export default function TvFormDialog({ open, onOpenChange, title, editing, onSave, children, testid, wide }) {
  const { can } = useAuth();
  const admin = can("tv_admin");
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className={`${wide ? "max-w-3xl" : "max-w-xl"} max-h-[90vh] overflow-y-auto`} data-testid={testid}>
        <DialogHeader>
          <DialogTitle className="font-serif">{title}</DialogTitle>
          <DialogDescription>
            {admin ? "Como Administrador, los cambios quedan aprobados y salen al aire según la grilla."
              : "Los cambios quedan sujetos a la aprobación del Administrador antes de emitirse o publicarse."}
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4">{children}</div>
        <DialogFooter className="gap-2">
          <button type="button" onClick={() => onOpenChange(false)} className="px-4 py-2 text-sm rounded-md border" data-testid={`${testid}-cancel`}>Cancelar</button>
          {!admin && !editing && (
            <button type="button" onClick={() => onSave(true)} className="px-4 py-2 text-sm rounded-md border border-violet-300 text-violet-700 hover:bg-violet-50" data-testid={`${testid}-save-submit`}>
              Guardar y enviar a aprobación
            </button>
          )}
          <button type="button" onClick={() => onSave(false)} className="px-4 py-2 text-sm rounded-md bg-nx-orange text-white font-semibold hover:bg-orange-600" data-testid={`${testid}-save`}>
            {admin ? "Guardar y aprobar" : editing ? "Guardar cambios" : "Guardar borrador"}
          </button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
