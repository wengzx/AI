from nicegui import ui


def show():
    ui.notify(f'Hello,{name.value}!')


with ui.card().classes('w-80'):
    ui.label('User Registration').classes('text-xl font-bold')
    name = ui.input('Name')
    email = ui.input('Email').props('type=email')
    password = ui.input('Password').props('type=password')
    ui.button('Register', on_click=show)

ui.run()
