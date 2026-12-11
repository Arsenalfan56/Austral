# logistica/forms.py
from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
import re
from .models import RegistroCalibracion, OrdenVibracion, DiagnosticoPredictivo, RegistroInforme

class RegistroCalibracionForm(forms.ModelForm):
    class Meta:
        model = RegistroCalibracion
        fields = ['equipo', 'cliente', 'tiene_precision', 'tiene_confiabilidad', 'cumple_estandares']

class OrdenVibracionForm(forms.ModelForm):
    class Meta:
        model = OrdenVibracion
        fields = ['equipo', 'cliente', 'diagnostico_completo', 'cumple_estandares', 'registro_estructurado']

def _construir_opciones_equipos_y_clientes():
    combinaciones = set()
    for reg in RegistroCalibracion.objects.all():
        combinaciones.add((reg.equipo, reg.cliente, reg.codigo_orden or ''))
    for ord_v in OrdenVibracion.objects.all():
        combinaciones.add((ord_v.equipo, ord_v.cliente, ord_v.codigo_orden or ''))
    
    mapa_equipos = {}
    for code, name in RegistroCalibracion.OPCIONES_EQUIPO_CALIBRACION:
        mapa_equipos[code] = name
    for code, name in OrdenVibracion.OPCIONES_EQUIPO_VIBRACION:
        mapa_equipos[code] = name
    
    mapa_clientes = {}
    for code, name in DiagnosticoPredictivo.OPCIONES_CLIENTE:
        mapa_clientes[code] = name
    
    opciones = []
    for equipo, cliente, codigo in combinaciones:
        if equipo and cliente:
            nombre_equipo = mapa_equipos.get(equipo, equipo)
            nombre_cliente = mapa_clientes.get(cliente, cliente)
            codigo_txt = f" (Orden: {codigo})" if codigo else ""
            valor = f"{equipo}|{cliente}|{codigo}"
            texto = f"{nombre_equipo} - {nombre_cliente}{codigo_txt}"
            opciones.append((valor, texto))
    
    opciones.sort(key=lambda x: x[1])
    return opciones


class DiagnosticoPredictivoForm(forms.ModelForm):
    fecha_inicio = forms.DateTimeField(
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%d/%m/%Y %H:%M'],
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'id': 'id_fecha_inicio'})
    )
    fecha_fin = forms.DateTimeField(
        required=True,
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%d/%m/%Y %H:%M'],
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local', 'id': 'id_fecha_fin',
            'onchange': "var inicio = document.getElementById('id_fecha_inicio').value; if(inicio) { this.min = inicio; if(this.value && this.value < inicio) this.value = ''; }"
        })
    )

    class Meta:
        model = DiagnosticoPredictivo
        fields = ['equipo', 'codigo_orden', 'cliente', 'servicio', 'fecha_inicio', 'fecha_fin']
        widgets = {
            'cliente': forms.Select(attrs={'id': 'id_cliente', 'style': 'pointer-events: none; background-color: #e9ecef;'}),
            'servicio': forms.Select(attrs={'id': 'id_servicio', 'style': 'pointer-events: none; background-color: #e9ecef;'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        opciones = _construir_opciones_equipos_y_clientes()
        
        self.fields['equipo'] = forms.ChoiceField(
            choices=opciones, label="Equipo", required=True,
            widget=forms.Select(attrs={'id': 'id_equipo', 'onchange': 'actualizarClienteYServicio(this.value);'})
        )
        
        self.fields['codigo_orden'] = forms.CharField(
            required=False, widget=forms.HiddenInput(attrs={'id': 'id_codigo_orden'})
        )

        # 🔧 PRE-CARGAR DATOS SI ESTAMOS EDITANDO O HAY DATOS INICIALES
        equipo_valor = None
        if self.instance and self.instance.equipo:
            equipo_valor = f"{self.instance.equipo}|{self.instance.cliente}|{self.instance.codigo_orden or ''}"
        elif self.initial.get('equipo'):
            equipo_valor = self.initial.get('equipo')
            
        if equipo_valor:
            partes = equipo_valor.split('|')
            equipo = partes[0]
            cliente = partes[1] if len(partes) > 1 else None
            codigo = partes[2] if len(partes) > 2 else None
            
            if cliente:
                if RegistroCalibracion.objects.filter(equipo=equipo, cliente=cliente, codigo_orden=codigo).exists():
                    self.fields['cliente'].initial = cliente
                    self.fields['servicio'].initial = 'calibracion'
                elif OrdenVibracion.objects.filter(equipo=equipo, cliente=cliente, codigo_orden=codigo).exists():
                    self.fields['cliente'].initial = cliente
                    self.fields['servicio'].initial = 'vibracion'

        if self.instance and self.instance.fecha_inicio:
            fecha_inicio_local = timezone.localtime(self.instance.fecha_inicio)
            self.fields['fecha_fin'].widget.attrs['min'] = fecha_inicio_local.strftime('%Y-%m-%dT%H:%M')

    def clean(self):
        cleaned_data = super().clean()
        fecha_inicio = cleaned_data.get("fecha_inicio")
        fecha_fin = cleaned_data.get("fecha_fin")
        equipo_valor = cleaned_data.get("equipo")

        if fecha_inicio and fecha_fin and fecha_fin < fecha_inicio:
            raise forms.ValidationError("La fecha de fin no puede ser anterior a la fecha de inicio.")
        
        ahora = timezone.now()
        if fecha_inicio and fecha_inicio > ahora:
            raise forms.ValidationError("La fecha de inicio del diagnóstico no puede ser una fecha futura.")
        if fecha_fin and fecha_fin > ahora:
            raise forms.ValidationError("La fecha de fin del diagnóstico no puede ser una fecha futura.")
        
        if equipo_valor:
            partes = equipo_valor.split('|')
            equipo = partes[0]
            cliente = partes[1] if len(partes) > 1 else None
            codigo = partes[2] if len(partes) > 2 else None
            
            cleaned_data['equipo'] = equipo
            cleaned_data['codigo_orden'] = codigo

            existe_diagnostico = DiagnosticoPredictivo.objects.filter(
                equipo=equipo, 
                codigo_orden=codigo
            ).exclude(pk=self.instance.pk).exists()

            if existe_diagnostico:
                raise forms.ValidationError(f"El equipo {equipo} (Orden: {codigo}) ya tiene un Diagnóstico Predictivo registrado. No se puede duplicar.")
            
            if cliente:
                registro = RegistroCalibracion.objects.filter(equipo=equipo, cliente=cliente, codigo_orden=codigo).first()
                if registro:
                    cleaned_data['cliente'] = registro.cliente
                    cleaned_data['servicio'] = 'calibracion'
                    return cleaned_data
                orden = OrdenVibracion.objects.filter(equipo=equipo, cliente=cliente, codigo_orden=codigo).first()
                if orden:
                    cleaned_data['cliente'] = orden.cliente
                    cleaned_data['servicio'] = 'vibracion'
                    return cleaned_data
            raise forms.ValidationError("No se encontró un registro válido para este equipo.")
        
        return cleaned_data


class RegistroInformeForm(forms.ModelForm):
    hora_inicio = forms.DateTimeField(
        label="Fecha y Hora de Inicio", required=False,
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%d/%m/%Y %H:%M'],
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local', 'id': 'id_hora_inicio',
            'onchange': "var fin = document.getElementById('id_hora_fin'); if(fin) { fin.min = this.value; if(fin.value && fin.value < this.value) fin.value = ''; }"
        })
    )
    hora_fin = forms.DateTimeField(
        label="Fecha y Hora de Fin", required=True,
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%d/%m/%Y %H:%M'],
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local', 'id': 'id_hora_fin',
            'onchange': "var inicio = document.getElementById('id_hora_inicio').value; if(inicio) { this.min = inicio; if(this.value && this.value < inicio) this.value = ''; }"
        })
    )

    class Meta:
        model = RegistroInforme
        fields = ['equipo', 'codigo_orden', 'cliente', 'servicio', 'hora_inicio', 'hora_fin']
        widgets = {
            'cliente': forms.Select(attrs={'id': 'id_cliente_informe', 'style': 'pointer-events: none; background-color: #e9ecef;'}),
            'servicio': forms.Select(attrs={'id': 'id_servicio_informe', 'style': 'pointer-events: none; background-color: #e9ecef;'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        opciones = _construir_opciones_equipos_y_clientes()
        
        self.fields['equipo'] = forms.ChoiceField(
            choices=opciones, label="Equipo", required=True,
            widget=forms.Select(attrs={'id': 'id_equipo_informe', 'onchange': 'actualizarClienteYServicioInforme(this.value); verificarDiagnostico(this.value);'})
        )
        
        self.fields['codigo_orden'] = forms.CharField(
            required=False, widget=forms.HiddenInput(attrs={'id': 'id_codigo_orden_informe'})
        )

        equipo_valor = None
        if self.instance and self.instance.equipo:
            equipo_valor = f"{self.instance.equipo}|{self.instance.cliente}|{self.instance.codigo_orden or ''}"
        elif self.initial.get('equipo'):
            equipo_valor = self.initial.get('equipo')
        
        if equipo_valor:
            partes = equipo_valor.split('|')
            equipo = partes[0]
            cliente = partes[1] if len(partes) > 1 else None
            codigo = partes[2] if len(partes) > 2 else None
            
            # 🔧 PRE-CARGAR CLIENTE Y SERVICIO
            if cliente:
                if RegistroCalibracion.objects.filter(equipo=equipo, cliente=cliente, codigo_orden=codigo).exists():
                    self.fields['cliente'].initial = cliente
                    self.fields['servicio'].initial = 'calibracion'
                elif OrdenVibracion.objects.filter(equipo=equipo, cliente=cliente, codigo_orden=codigo).exists():
                    self.fields['cliente'].initial = cliente
                    self.fields['servicio'].initial = 'vibracion'

            qs = DiagnosticoPredictivo.objects.filter(equipo=equipo, fecha_fin__isnull=False)
            if cliente:
                qs = qs.filter(cliente=cliente)
            if codigo:
                qs = qs.filter(codigo_orden=codigo)
            ultimo_diagnostico = qs.order_by('-fecha_fin').first()
            
            if ultimo_diagnostico and ultimo_diagnostico.fecha_fin:
                # ✅ CORRECCIÓN: Convertir a hora local antes de asignar el mínimo y el valor inicial
                fecha_fin_local = timezone.localtime(ultimo_diagnostico.fecha_fin)
                self.fields['hora_inicio'].widget.attrs['min'] = fecha_fin_local.strftime('%Y-%m-%dT%H:%M')
                self.fields['hora_inicio'].initial = fecha_fin_local.strftime('%Y-%m-%dT%H:%M')

    def clean(self):
        cleaned_data = super().clean()
        hora_inicio = cleaned_data.get("hora_inicio")
        hora_fin = cleaned_data.get("hora_fin")
        equipo_valor = cleaned_data.get("equipo")

        if hora_inicio and hora_fin and hora_fin < hora_inicio:
            raise forms.ValidationError("La hora de fin no puede ser anterior a la hora de inicio.")
        
        ahora = timezone.now()
        if hora_inicio and hora_inicio > ahora:
            raise forms.ValidationError("La hora de inicio del informe no puede ser en el futuro.")
        if hora_fin and hora_fin > ahora:
            raise forms.ValidationError("La hora de fin del informe no puede ser en el futuro.")
        
        if equipo_valor:
            partes = equipo_valor.split('|')
            equipo = partes[0]
            cliente = partes[1] if len(partes) > 1 else None
            codigo = partes[2] if len(partes) > 2 else None
            
            cleaned_data['equipo'] = equipo
            cleaned_data['codigo_orden'] = codigo

            existe_informe = RegistroInforme.objects.filter(
                equipo=equipo, 
                codigo_orden=codigo
            ).exclude(pk=self.instance.pk).exists()

            if existe_informe:
                raise forms.ValidationError(f"El equipo {equipo} (Orden: {codigo}) ya tiene un Registro de Informe. No se puede duplicar la métrica de tiempo.")
            
            qs = DiagnosticoPredictivo.objects.filter(equipo=equipo, fecha_fin__isnull=False)
            if cliente:
                qs = qs.filter(cliente=cliente)
            if codigo:
                qs = qs.filter(codigo_orden=codigo)
            ultimo_diagnostico = qs.order_by('-fecha_fin').first()
            
            if not ultimo_diagnostico:
                raise forms.ValidationError(
                    f"No existe un Diagnóstico Predictivo para este equipo (Orden: {codigo or 'N/A'}). "
                    "Por favor, regístrelo primero en 'Diagnósticos Predictivos'."
                )
            
            if hora_inicio and ultimo_diagnostico.fecha_fin:
                # ✅ CORRECCIÓN: Convertir a hora local para la validación y el mensaje de error
                fecha_fin_local = timezone.localtime(ultimo_diagnostico.fecha_fin)
                if hora_inicio < fecha_fin_local:
                    raise forms.ValidationError(
                        f"La hora de inicio del informe no puede ser anterior a la fecha de fin del diagnóstico ({fecha_fin_local.strftime('%d/%m/%Y %H:%M')})."
                    )
            
            if cliente:
                registro = RegistroCalibracion.objects.filter(equipo=equipo, cliente=cliente, codigo_orden=codigo).first()
                if registro:
                    cleaned_data['cliente'] = registro.cliente
                    cleaned_data['servicio'] = 'calibracion'
                    return cleaned_data
                orden = OrdenVibracion.objects.filter(equipo=equipo, cliente=cliente, codigo_orden=codigo).first()
                if orden:
                    cleaned_data['cliente'] = orden.cliente
                    cleaned_data['servicio'] = 'vibracion'
                    return cleaned_data
            raise forms.ValidationError("No se encontró un registro válido para este equipo.")
        
        return cleaned_data


class RegistroUsuarioForm(forms.Form):
    nombre_completo = forms.CharField(max_length=150, label="Nombre completo",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Rubén Pérez'}))
    email = forms.EmailField(label="Correo electrónico",
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'}))
    telefono = forms.CharField(max_length=20, label="Número de teléfono",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+58 412 1234567'}))
    username = forms.CharField(max_length=150, label="Nombre de usuario",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'usuario123'}))
    password1 = forms.CharField(label="Contraseña",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '********'}))
    password2 = forms.CharField(label="Confirmar contraseña",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '********'}))

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError("Este nombre de usuario ya está en uso. Elige otro.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("Este correo ya está registrado.")
        return email

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if not re.match(r'^[\+\d\s\-]+$', telefono):
            raise ValidationError("El teléfono solo puede contener números, espacios, '+' y '-'.")
        if len(telefono.replace(' ', '').replace('-', '').replace('+', '')) < 7:
            raise ValidationError("El teléfono es demasiado corto.")
        return telefono

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise ValidationError("Las contraseñas no coinciden.")
