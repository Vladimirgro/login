from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.forms.auth_forms import (
    LoginForm,
    RegisterForm,
    ChangePasswordForm,
    ForgotPasswordForm,
    ResetPasswordForm
)
from app.services.auth_service import AuthService
from app.extensions import db

auth_bp = Blueprint('auth', __name__, template_folder='../templates/auth')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user, error = AuthService.authenticate(form.login.data, form.password.data)
        if error:
            flash(error, 'danger')
        else:
            login_user(user, remember=form.remember_me.data)
            flash(f'¡Bienvenido de nuevo, {user.nombre}!', 'success')
            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/'):
                next_page = url_for('main.dashboard')
            return redirect(next_page)

    return render_template('auth/login.html', form=form)

@auth_bp.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    logout_user()
    flash('Has cerrado sesión correctamente.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        if current_user.has_permission('usuarios.crear'):
            return redirect(url_for('users.create'))
        return redirect(url_for('main.dashboard'))

    flash('El registro público de cuentas está deshabilitado. Administradores autorizados pueden crear usuarios desde la gestión de usuarios.', 'warning')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    return render_template('auth/profile.html', user=current_user)

@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash('La contraseña actual es incorrecta.', 'danger')
        else:
            AuthService.reset_password(current_user, form.new_password.data)
            flash('Tu contraseña ha sido actualizada exitosamente.', 'success')
            return redirect(url_for('auth.profile'))

    return render_template('auth/change_password.html', form=form)

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = AuthService.authenticate.__globals__['Usuario'].query.filter_by(
            email=form.email.data.strip().lower()
        ).first()

        if user:
            token = AuthService.generate_reset_token(user)
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            # En producción se enviaría por e-mail, mostramos el enlace simulado en Flash para desarrollo:
            flash(f'Instrucciones enviadas. Enlace simulado de restablecimiento: {reset_url}', 'info')
        else:
            # Por seguridad no revelamos si existe o no el correo
            flash('Si el correo electrónico está registrado, recibirás las instrucciones de recuperación.', 'info')

        return redirect(url_for('auth.login'))

    return render_template('auth/forgot_password.html', form=form)

@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    user = AuthService.verify_reset_token(token)
    if not user:
        flash('El enlace de restablecimiento es inválido o ha expirado.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        AuthService.reset_password(user, form.password.data)
        flash('Tu contraseña ha sido restablecida exitosamente. Ya puedes iniciar sesión.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/reset_password.html', form=form, token=token)
